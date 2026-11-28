"""Oracle 접속과 결과 표 출력. 글에 싣는 결과는 모두 이 모듈이 만든다."""
import datetime
import os
import re
import unicodedata
from pathlib import Path

import oracledb

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
DSN = os.environ.get("SQLD_DSN", "localhost:15210/FREEPDB1")


def connect():
    return oracledb.connect(user="sqld", password="sqld", dsn=DSN)


def run_script(conn, path: Path) -> None:
    """세미콜론으로 나눈 문장을 차례로 실행한다(PL/SQL 블록은 쓰지 않는다)."""
    text = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
    with conn.cursor() as cur:
        for stmt in (s.strip() for s in text.split(";")):
            if stmt and stmt.upper() != "COMMIT":
                cur.execute(stmt)
    conn.commit()


def width(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def cell(v) -> str:
    if v is None:
        return "(null)"
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%d") if v.time() == datetime.time() else v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def table(cols: list[str], rows: list[tuple]) -> str:
    data = [[cell(v) for v in r] for r in rows]
    w = [max([width(c)] + [width(r[i]) for r in data]) for i, c in enumerate(cols)]
    pad = lambda s, n: s + " " * (n - width(s))
    lines = [" ".join(pad(c, w[i]) for i, c in enumerate(cols)).rstrip(),
             " ".join("-" * n for n in w)]
    lines += [" ".join(pad(v, w[i]) for i, v in enumerate(r)).rstrip() for r in data]
    lines.append(f"({len(data)}개 행)")
    return "\n".join(lines)


def query(conn, sql: str, params=None) -> tuple[list[str], list[tuple]]:
    with conn.cursor() as cur:
        cur.execute(sql, params or {})
        return [d[0] for d in cur.description], cur.fetchall()


def show(conn, sql: str, save_as: str | None = None, params=None) -> str:
    """SQL을 실행하고 결과 표 문자열을 돌려준다. save_as면 outputs/에 'SQL + 결과'를 저장한다."""
    cols, rows = query(conn, sql, params)
    out = table(cols, rows)
    if save_as:
        OUTPUTS.mkdir(exist_ok=True)
        (OUTPUTS / f"{save_as}.txt").write_text(out + "\n", encoding="utf-8")
    return out


def error_of(conn, sql: str) -> str:
    """실패하는 SQL의 Oracle 오류 코드와 메시지 첫 줄.

    Oracle은 실패한 문장만 되돌린다(문장 수준 롤백). 트랜잭션 전체는 그대로 두므로 롤백하지 않는다.
    """
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
    except oracledb.DatabaseError as e:
        return str(e).splitlines()[0]
    raise AssertionError("오류가 나야 하는 SQL이 성공했다: " + sql)


def save(name: str, text: str) -> None:
    """글에 싣는 오류 메시지 등 표가 아닌 출력을 outputs/에 남긴다(여러 번 부르면 이어 쓴다)."""
    OUTPUTS.mkdir(exist_ok=True)
    with open(OUTPUTS / f"{name}.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")


def execute(conn, sql: str, save_as: str | None = None, label: str | None = None) -> int:
    """DML을 실행하고 영향받은 행 수를 돌려준다. save_as면 '라벨: N개 행'을 outputs/에 이어 쓴다."""
    with conn.cursor() as cur:
        cur.execute(sql)
        n = cur.rowcount
    if save_as:
        save(save_as, f"{label or sql.split()[0].upper()}: {n}개 행")
    return n


def connect_as(user: str, password: str):
    return oracledb.connect(user=user, password=password, dsn=DSN)
