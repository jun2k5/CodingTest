"""설정 파일에서 평문 비밀로 보이는 줄을 찾는다. 값은 출력하지 않는다."""
import re

PAT = re.compile(r"(?i)^[ ]*([a-z_]*(?:password|secret|token|key)[a-z_]*)[ ]*=[ ]*([^ ].*)$")
REF = re.compile(r"^(?:[$]{[A-Z_]+}|vault:.+)$")


def scan(text: str) -> list[str]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        m = PAT.match(line)
        if m and not REF.match(m.group(2).strip()):
            out.append(f"{n}행 {m.group(1)}: 평문 의심")
    return out


if __name__ == "__main__":
    sample = "host = db1" + chr(10) + "db_password = local-test" + chr(10) + "api_key = ${API_KEY}" + chr(10) + "hss_secret = vault:hss/admin"
    print(scan(sample))
