"""07편: 데이터 모델과 SQL - NULL 속성, 관계와 조인, 모델이 표현하는 트랜잭션."""
from sqld import error_of, save, show


def test_null_arithmetic_is_null(conn):
    out = show(conn, """
        SELECT ENAME, SAL, COMM, SAL + COMM AS TOTAL
        FROM EMP WHERE DEPTNO = 20 OR EMPNO = 1001 ORDER BY EMPNO""", save_as="07_null_arith")
    assert "김대표 9000 (null) (null)" in " ".join(out.split())


def test_aggregate_functions_ignore_null(conn):
    out = show(conn, """
        SELECT COUNT(*) AS CNT_ALL, COUNT(COMM) AS CNT_COMM, SUM(COMM) AS SUM_COMM,
               ROUND(AVG(COMM), 1) AS AVG_COMM, ROUND(AVG(NVL(COMM, 0)), 1) AS AVG_NVL
        FROM EMP""", save_as="07_null_agg")
    assert out.splitlines()[2].split() == ["12", "3", "800", "266.7", "66.7"]


def test_equals_null_finds_nothing(conn):
    out = show(conn, """
        SELECT (SELECT COUNT(*) FROM EMP WHERE COMM = NULL)  AS EQ_NULL,
               (SELECT COUNT(*) FROM EMP WHERE COMM IS NULL) AS IS_NULL,
               (SELECT COUNT(*) FROM EMP WHERE COMM <> 0)    AS NOT_ZERO
        FROM DUAL""", save_as="07_null_compare")
    assert out.splitlines()[2].split() == ["0", "9", "2"]


def test_self_join_reads_recursive_relationship(conn):
    out = show(conn, """
        SELECT E.EMPNO, E.ENAME, M.ENAME AS MANAGER
        FROM EMP E JOIN EMP M ON E.MGR = M.EMPNO
        WHERE E.DEPTNO = 10 ORDER BY E.EMPNO""", save_as="07_self_join")
    assert out.endswith("(4개 행)")       # 관리자가 없는 김대표는 내부 조인에서 빠진다


def test_identifying_relationship_requires_parent_first(conn):
    err = error_of(conn, "INSERT INTO ORDER_ITEM VALUES (1, 1, '키보드', 1)")
    save("07_errors", err)
    assert err.startswith("ORA-02291")    # 부모 키가 없다


def count(conn, table):
    return int(show(conn, f"SELECT COUNT(*) AS CNT FROM {table}").splitlines()[2])


def test_failed_statement_rolls_back_only_itself(conn):
    cur = conn.cursor()
    cur.execute("INSERT INTO ORDERS VALUES (1, DATE '2026-11-23')")
    cur.execute("INSERT INTO ORDER_ITEM VALUES (1, 1, '키보드', 1)")
    err = error_of(conn, "INSERT INTO ORDER_ITEM VALUES (1, 2, '마우스', 0)")   # CHECK 위반
    save("07_errors", err)
    assert err.startswith("ORA-02290")
    assert (count(conn, "ORDERS"), count(conn, "ORDER_ITEM")) == (1, 1)       # 앞의 두 INSERT는 남아 있다
    conn.rollback()                                                           # 주문 전체를 취소하려면 직접 ROLLBACK
    assert (count(conn, "ORDERS"), count(conn, "ORDER_ITEM")) == (0, 0)


def test_practice_q1_avg_ignores_null_but_not_zero(conn):
    out = show(conn, """
        SELECT AVG(BONUS) AS AVG_BONUS FROM (
            SELECT 100 AS BONUS FROM DUAL UNION ALL SELECT NULL FROM DUAL
            UNION ALL SELECT 200 FROM DUAL UNION ALL SELECT 0 FROM DUAL)""")
    assert out.splitlines()[2].strip() == "100"
