"""요청 원문을 그대로 보내고 응답 원문을 보여 준다(본문은 앞 2줄만)."""
import socket
import sys

CRLF = "\r\n"
req = sys.argv[1].encode()
for line in req.decode().split(CRLF)[:-1]:
    print("> " + line + "[CRLF]")
with socket.create_connection(("127.0.0.1", 8080)) as s:
    s.sendall(req)
    data = b""
    while chunk := s.recv(4096):
        data += chunk
head, _, body = data.partition(b"\r\n\r\n")
for line in head.decode().split(CRLF):
    if not line.startswith(("Date:", "ETag:", "Last-Modified:")):
        print("< " + line)
print("본문:", body.decode().strip().splitlines()[:2])
