"""02편: 한 줄을 받아 대문자로 돌려주는 TCP 서버(포트 9000)."""
import socket

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 9000))
    srv.listen()
    for _ in range(2):
        conn, addr = srv.accept()
        with conn:
            data = conn.recv(1024)
            conn.sendall(data.upper())
