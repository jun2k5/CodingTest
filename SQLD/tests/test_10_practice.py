"""10편 연습 문제 정답 확인."""
from sqld import show


def one(conn, sql):
    return show(conn, sql).splitlines()[2].split()


def test_practice_q1_and_or_precedence(conn):
    # JOB = 'DEV' OR JOB = 'SALES' AND SAL > 3000  →  DEV 전체(4) + (SALES 이면서 3000 초과: 0)
    assert one(conn, "SELECT COUNT(*) FROM EMP WHERE JOB = 'DEV' OR JOB = 'SALES' AND SAL > 3000") == ["4"]


def test_practice_q2_not_in_with_null_in_list(conn):
    assert one(conn, "SELECT COUNT(*) FROM EMP WHERE MGR NOT IN (1001, NULL)") == ["0"]


def test_practice_q3_between_reversed_bounds(conn):
    assert one(conn, "SELECT COUNT(*) FROM EMP WHERE SAL BETWEEN 3500 AND 3000") == ["0"]


def test_practice_q4_like_underscore(conn):
    assert one(conn, "SELECT COUNT(*) FROM EMP WHERE ENAME LIKE '__발'") == ["1"]
