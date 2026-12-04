import socket
import threading

from shared.protocol import DEFAULT_UDP_PORT, MAX_UDP_DATAGRAM, decode_datagram, encode_datagram


class UDPServer:
    """UDP server for connectionless room chat datagrams."""

    def __init__(self, host='0.0.0.0', port=DEFAULT_UDP_PORT, on_message=None):
        self.host = host
        self.port = port
        self.on_message = on_message or (lambda addr, msg: None)
        self._socket = None
        self._thread = None
        self._lock = threading.RLock()
        self._send_lock = threading.Lock()
        self._closed = False

    def start(self):
        with self._lock:
            if self._socket is not None or self._closed:
                raise RuntimeError('UDP server already started or closed')
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.bind((self.host, self.port))
                sock.settimeout(0.2)
            except BaseException:
                sock.close()
                raise
            self.port = sock.getsockname()[1]
            self._socket = sock
            self._thread = threading.Thread(target=self._receive, daemon=True)
            self._thread.start()

    def _receive(self):
        while not self._closed:
            try:
                data, addr = self._socket.recvfrom(MAX_UDP_DATAGRAM + 1)
            except socket.timeout:
                continue
            except ConnectionResetError:
                # Ignore Windows ICMP port-unreachable errors from stale peer sockets.
                continue
            except OSError:
                break
            try:
                message = decode_datagram(data)
            except ValueError:
                continue
            self.on_message(addr, message)

    def send(self, addr, msg):
        datagram = encode_datagram(msg)
        with self._lock:
            sock = self._socket
            if sock is None or self._closed:
                raise OSError('UDP server is closed')
        with self._send_lock:
            sock.sendto(datagram, addr)

    def send_many(self, deliveries):
        for addr, msg in deliveries:
            try:
                self.send(addr, msg)
            except OSError:
                continue

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            sock = self._socket
            self._socket = None
        if sock is not None:
            sock.close()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=2)
