import queue
import socket
import threading

from shared.protocol import (
    DEFAULT_UDP_PORT,
    MAX_UDP_DATAGRAM,
    MessageType,
    decode_datagram,
    encode_datagram,
    make_message,
)


class UDPChatClient:
    """UDP client dedicated to sending and receiving in-game chat datagrams."""

    def __init__(self, host, port=DEFAULT_UDP_PORT, token=None):
        self.host = host
        self.port = port
        self._token = token
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket.bind(('', 0))
        self._socket.settimeout(0.2)
        self._messages = queue.Queue()
        self._send_lock = threading.Lock()
        self._closed = threading.Event()
        self._thread = threading.Thread(target=self._receive, daemon=True)
        self._thread.start()
        if self._token:
            self.register()

    def set_token(self, token):
        self._token = token
        if token:
            self.register()

    def _send(self, msg):
        if self._closed.is_set():
            return False
        datagram = encode_datagram(msg)
        with self._send_lock:
            if self._closed.is_set():
                return False
            self._socket.sendto(datagram, (self.host, self.port))
        return True

    def register(self):
        if not self._token:
            return False
        return self._send(make_message(MessageType.CHAT_REGISTER, token=self._token))

    def send_chat(self, text):
        if not self._token:
            return False
        return self._send(make_message(MessageType.CHAT_SEND, token=self._token, text=text))

    def _receive(self):
        while not self._closed.is_set():
            try:
                data, _ = self._socket.recvfrom(MAX_UDP_DATAGRAM + 1)
            except socket.timeout:
                continue
            except ConnectionResetError:
                continue
            except OSError:
                break
            try:
                message = decode_datagram(data)
            except ValueError:
                continue
            self._messages.put(message)

    def poll_messages(self) -> list[dict]:
        messages = []
        while True:
            try:
                messages.append(self._messages.get_nowait())
            except queue.Empty:
                return messages

    def close(self):
        self._closed.set()
        try:
            self._socket.close()
        except OSError:
            pass
        if self._thread is not threading.current_thread():
            self._thread.join(timeout=2)
