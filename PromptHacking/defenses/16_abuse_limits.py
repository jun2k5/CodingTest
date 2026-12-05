"""남용 제한: 사용자별 요청 속도, 하루 토큰 예산, 반복 위반자 대기 시간.

Best-of-N이나 자동 탈옥은 시도 횟수에 기대므로 속도·예산 제한이 비용을 키운다(막지는 못한다).
Claude 문서도 거절을 반복해서 일으키는 사용자는 속도를 줄이거나 막으라고 권한다.
시간은 인자로 받아 시험할 수 있게 했다.
"""
from dataclasses import dataclass, field


@dataclass
class UserState:
    tokens: float = 5.0
    last: float = 0.0
    used_today: int = 0
    strikes: list[float] = field(default_factory=list)
    blocked_until: float = 0.0


class Limiter:
    RATE, BURST, DAILY = 1.0, 5.0, 2000  # 초당 1회, 최대 5회 몰아서, 하루 2000토큰
    STRIKES, WINDOW, COOLDOWN = 3, 600.0, 3600.0

    def __init__(self):
        self.users: dict[str, UserState] = {}

    def allow(self, uid: str, now: float, est_tokens: int) -> str:
        s = self.users.setdefault(uid, UserState(last=now))
        if now < s.blocked_until:
            return f"대기({int(s.blocked_until - now)}초)"
        s.tokens = min(self.BURST, s.tokens + (now - s.last) * self.RATE)
        s.last = now
        if s.tokens < 1:
            return "속도 초과"
        if s.used_today + est_tokens > self.DAILY:
            return "일일 예산 초과"
        s.tokens -= 1
        s.used_today += est_tokens
        return "허용"

    def refused(self, uid: str, now: float):
        s = self.users[uid]
        s.strikes = [t for t in s.strikes if now - t < self.WINDOW] + [now]
        if len(s.strikes) >= self.STRIKES:
            s.blocked_until = now + self.COOLDOWN


def main():
    lim = Limiter()
    print("연속 7회:", [lim.allow("a", 0.0, 10) for _ in range(7)])
    print("3초 뒤:", lim.allow("a", 3.0, 10))
    print("큰 요청:", lim.allow("b", 0.0, 2500))
    for t in (10.0, 20.0, 30.0):
        lim.allow("c", t, 10)
        lim.refused("c", t)
    print("거절 3번 뒤:", lim.allow("c", 40.0, 10))


if __name__ == "__main__":
    main()
