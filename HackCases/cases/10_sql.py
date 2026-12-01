"""문자열로 이어 붙인 질의와 매개변수 질의의 차이를 메모리 DB에서 확인한다."""
import sqlite3


def db() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.execute("create table book(id integer, guest text)")
    c.executemany("insert into book values(?, ?)", [(1, "kim"), (2, "O'Neil")])
    return c


def unsafe(c: sqlite3.Connection, guest: str) -> list:
    return c.execute("select id from book where guest = '" + guest + "'").fetchall()


def safe(c: sqlite3.Connection, guest: str) -> list:
    return c.execute("select id from book where guest = ?", (guest,)).fetchall()


if __name__ == "__main__":
    c = db()
    print("매개변수 질의:", safe(c, "O'Neil"))
    try:
        unsafe(c, "O'Neil")
    except sqlite3.OperationalError:
        print("문자열 연결: 입력의 따옴표가 SQL 문법으로 해석돼 오류")
