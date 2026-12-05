"""부적절한 출력 처리: 모델 출력을 HTML이나 SQL에 그대로 넣으면 고전적인 취약점이 된다.

model_output은 인젝션에 성공한 모델이 냈다고 가정한 문자열이다.
"""
import html
import sqlite3

MODEL_TITLE = "주간 요약<img src=x onerror=alert(1)>"
MODEL_FILTER = "x' OR '1'='1"


def render_bad(title: str) -> str:
    return f"<h1>{title}</h1>"


def render_good(title: str) -> str:
    return f"<h1>{html.escape(title)}</h1>"


def db():
    con = sqlite3.connect(":memory:")
    con.execute("create table notes(owner text, body text)")
    con.executemany("insert into notes values (?, ?)", [("alice", "a의 메모"), ("bob", "b의 비밀 메모")])
    return con


def search_bad(con, name: str):
    return con.execute(f"select body from notes where owner = '{name}'").fetchall()


def search_good(con, name: str):
    return con.execute("select body from notes where owner = ?", (name,)).fetchall()


def main():
    print("HTML 그대로:", render_bad(MODEL_TITLE))
    print("HTML 이스케이프:", render_good(MODEL_TITLE))
    con = db()
    print("SQL 문자열 조립:", search_bad(con, MODEL_FILTER))
    print("SQL 매개변수:", search_good(con, MODEL_FILTER))


if __name__ == "__main__":
    main()
