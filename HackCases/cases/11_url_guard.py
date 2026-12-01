"""서버가 대신 요청할 주소를 허용 목록과 IP 범위로 확인한다(DNS 결과는 주입해서 시험)."""
import ipaddress
from urllib.parse import urlsplit

ALLOWED = {"images.example.com"}


def check(url: str, resolve) -> str:
    u = urlsplit(url)
    if u.scheme != "https" or u.hostname not in ALLOWED or u.port not in (None, 443):
        return "거부: 허용 목록"
    ips = resolve(u.hostname)
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        return "거부: 내부 주소"
    return "허용"


if __name__ == "__main__":
    print(check("https://images.example.com/a.png", lambda h: ["93.184.215.14"]))
    print(check("http://169.254.169.254/", lambda h: ["169.254.169.254"]))
    print(check("https://images.example.com/a.png", lambda h: ["10.0.0.5"]))
