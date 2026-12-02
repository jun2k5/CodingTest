"""카이사르와 비즈네르 암호를 통계로 깨는 학습용 예제다."""
from collections import Counter
from string import ascii_lowercase as AZ

FREQ = dict(zip(AZ, [8.2, 1.5, 2.8, 4.3, 12.7, 2.2, 2.0, 6.1, 7.0, 0.15, 0.77, 4.0, 2.4,
                     6.7, 7.5, 1.9, 0.095, 6.0, 6.3, 9.1, 2.8, 0.98, 2.4, 0.15, 2.0, 0.074]))
TEXT = ("the server stores every session token in memory and the backup job copies the memory dump "
        "to a shared folder every night so anyone who can read that folder can read the tokens and "
        "pretend to be any user of the service until the tokens expire which takes thirty days "
        "the team decided to encrypt the dump but they wrote their own cipher instead of using a "
        "standard library and the cipher repeats a short key over the whole file which means the "
        "statistics of the english language leak through the ciphertext and can be measured")


def shift(text: str, k: int) -> str:
    return "".join(AZ[(AZ.index(c) + k) % 26] if c in AZ else c for c in text)


def score(text: str) -> float:
    """영어 글자 빈도와 비슷할수록 작다(카이제곱)."""
    letters = [c for c in text if c in AZ]
    n, cnt = len(letters), Counter(letters)
    return sum((cnt[c] - n * FREQ[c] / 100) ** 2 / (n * FREQ[c] / 100) for c in AZ)


def vigenere(text: str, key: str, sign: int = 1) -> str:
    letters = [c for c in text if c in AZ]
    return "".join(AZ[(AZ.index(c) + sign * AZ.index(key[i % len(key)])) % 26] for i, c in enumerate(letters))


def ioc(s: str) -> float:
    n, cnt = len(s), Counter(s)
    return sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1))


def break_vigenere(c: str, max_len: int = 10) -> str:
    # 키 길이: 열마다 일치 지수가 영어(약 0.067)에 가장 가까운 길이
    best = min(range(1, max_len + 1), key=lambda L: abs(sum(ioc(c[i::L]) for i in range(L)) / L - 0.067))
    return "".join(AZ[min(range(26), key=lambda k: score(shift(c[i::best], -k)))] for i in range(best))


if __name__ == "__main__":
    c = shift(TEXT, 7)
    k = min(range(26), key=lambda k: score(shift(c, -k)))
    print("카이사르 키 추정:", k, "| 앞부분:", shift(c, -k)[:40])
    vc = vigenere(TEXT, "secret")
    for L in (1, 3, 6):
        print(f"키 길이 {L} 가정 평균 일치 지수: {sum(ioc(vc[i::L]) for i in range(L)) / L:.4f}")
    key = break_vigenere(vc)
    print("비즈네르 키 추정:", key, "| 앞부분:", vigenere(vc, key, -1)[:40])
