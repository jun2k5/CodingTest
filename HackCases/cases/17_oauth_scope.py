"""연동 앱 토큰을 범위·출발 주소·갱신 토큰 재사용으로 제한한다."""
import ipaddress


def access(token: dict, scope: str, ip: str) -> str:
    if scope not in token["scopes"]:
        return "거부: 범위"
    if not any(ipaddress.ip_address(ip) in ipaddress.ip_network(n) for n in token["networks"]):
        return "거부: 주소"
    return "허용"


class Refresh:
    def __init__(self):
        self.current, self.used, self.revoked = "r1", set(), False

    def rotate(self, value: str) -> str:
        if self.revoked:
            return "거부: 전체 폐기됨"
        if value in self.used:
            self.revoked = True
            return "재사용 감지: 전체 폐기"
        if value != self.current:
            return "거부"
        self.used.add(value)
        self.current = f"r{len(self.used) + 1}"
        return self.current


if __name__ == "__main__":
    t = {"scopes": {"chat.read"}, "networks": ["203.0.113.0/24"]}
    print(access(t, "chat.read", "203.0.113.8"))
    print(access(t, "case.export", "203.0.113.8"))
    print(access(t, "chat.read", "198.51.100.7"))
    r = Refresh()
    print(r.rotate("r1"), "/", r.rotate("r1"), "/", r.rotate("r2"))
