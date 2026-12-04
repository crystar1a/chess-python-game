import threading

from server.net.tcp_server import TCPServer
from server.net.udp_server import UDPServer
from server.rooms import RoomManager
from server.auth import AuthService, UserStore
from shared.protocol import DEFAULT_TCP_PORT, DEFAULT_UDP_PORT


def main():
    store = UserStore()
    rooms = RoomManager(AuthService(store))
    # Serialize routing and delivery so simultaneous requests retain server order.
    lock = threading.RLock()

    def on_message(conn_id, message):
        with lock:
            server.send_many(rooms.handle_message(conn_id, message))

    def on_disconnect(conn_id):
        with lock:
            server.send_many(rooms.on_disconnect(conn_id))

    def on_udp_message(addr, message):
        with lock:
            udp_server.send_many(rooms.handle_udp_message(addr, message))

    server = TCPServer(host='0.0.0.0', port=DEFAULT_TCP_PORT,
                       on_message=on_message, on_disconnect=on_disconnect)
    udp_server = UDPServer(host='0.0.0.0', port=DEFAULT_UDP_PORT,
                           on_message=on_udp_message)
    udp_server.start()
    rooms.udp_port = udp_server.port
    server.start()
    print(f'TCP server listening on port {server.port}', flush=True)
    print(f'UDP chat server listening on port {udp_server.port}', flush=True)
    try:
        wake = threading.Event()
        while not wake.wait(0.1):
            with lock:
                server.send_many(rooms.check_timeouts())
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
        udp_server.close()
        store.close()


if __name__ == '__main__':
    main()
