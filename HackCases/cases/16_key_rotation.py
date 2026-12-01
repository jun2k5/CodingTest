"""kid로 서명 키를 구분하고, 교체·폐기와 서버 쪽 세션 확인을 함께 한다."""
import hashlib
import hmac


class Signer:
    def __init__(self):
        self.keys: dict[str, bytes] = {}
        self.sessions: set[str] = set()

    def issue(self, kid: str, sid: str, user: str) -> str:
        self.sessions.add(sid)
        return self.sign(self.keys[kid], kid, sid, user)

    @staticmethod
    def sign(key: bytes, kid: str, sid: str, user: str) -> str:
        body = f"{kid}.{sid}.{user}"
        return body + "." + hmac.new(key, body.encode(), hashlib.sha256).hexdigest()

    def verify(self, token: str) -> str:
        kid, sid, user, sig = token.split(".")
        if kid not in self.keys:
            return "거부: 폐기된 키"
        good = hmac.new(self.keys[kid], f"{kid}.{sid}.{user}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(good, sig):
            return "거부: 서명"
        return "허용" if sid in self.sessions else "거부: 발급 기록 없음"


if __name__ == "__main__":
    s = Signer()
    s.keys["k1"] = b"old"
    real = s.issue("k1", "s1", "kim")
    fake = Signer.sign(b"old", "k1", "s999", "kim")
    print("정상 토큰:", s.verify(real))
    print("유출된 키로 만든 토큰:", s.verify(fake))
    s.keys["k2"] = b"new"
    del s.keys["k1"]
    print("키 교체 후 이전 토큰:", s.verify(real))
