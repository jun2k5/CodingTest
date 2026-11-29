import socket, sys, time
port = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
try:
    with socket.create_connection(("127.0.0.1", port), timeout=2) as s:
        s.sendall(b"hello tcp\n")
        print("응답:", s.recv(1024).decode().strip())
        if len(sys.argv) > 2:
            time.sleep(float(sys.argv[2]))
except OSError as e:
    print("오류:", type(e).__name__, e)
