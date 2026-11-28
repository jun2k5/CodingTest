"""13편: 표준(ANSI) 조인 - INNER, USING, NATURAL, CROSS, OUTER(LEFT·RIGHT·FULL), ON과 WHERE의 차이."""
from sqld import error_of, save, show


def n(out):
    return int(out.splitlines()[-1].strip("()개 행"))


def count(conn, sql):
    return int(show(conn, f"SELECT COUNT(*) AS C FROM ({sql})").splitlines()[2])


def test_join_counts(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM EMP E INNER JOIN DEPT D ON E.DEPTNO = D.DEPTNO)      AS INNER_,
        (SELECT COUNT(*) FROM EMP E LEFT OUTER JOIN DEPT D ON E.DEPTNO = D.DEPTNO) AS LEFT_,
        (SELECT COUNT(*) FROM EMP E RIGHT OUTER JOIN DEPT D ON E.DEPTNO = D.DEPTNO) AS RIGHT_,
        (SELECT COUNT(*) FROM EMP E FULL OUTER JOIN DEPT D ON E.DEPTNO = D.DEPTNO) AS FULL_,
        (SELECT COUNT(*) FROM EMP CROSS JOIN DEPT)                                 AS CROSS_
        FROM DUAL""", save_as="13_counts")
    assert out.splitlines()[2].split() == ["11", "12", "12", "13", "48"]


def test_full_outer_join_rows(conn):
    out = show(conn, """SELECT E.ENAME, D.DEPTNO, D.DNAME FROM EMP E FULL OUTER JOIN DEPT D ON E.DEPTNO = D.DEPTNO
                        WHERE E.EMPNO IS NULL OR D.DEPTNO IS NULL""", save_as="13_full")
    assert n(out) == 2


def test_using_merges_join_column(conn):
    out = show(conn, """SELECT DEPTNO, E.ENAME, D.DNAME FROM EMP E JOIN DEPT D USING (DEPTNO)
                        WHERE DEPTNO = 30 ORDER BY E.ENAME""", save_as="13_using")
    assert n(out) == 2


def test_using_column_cannot_have_qualifier(conn):
    err = error_of(conn, "SELECT D.DEPTNO FROM EMP E JOIN DEPT D USING (DEPTNO)")
    save("13_errors", err)
    assert err.startswith("ORA-25154")


def test_natural_join_uses_same_named_columns(conn):
    assert count(conn, "SELECT * FROM EMP NATURAL JOIN DEPT") == 11


def test_natural_join_column_cannot_have_qualifier(conn):
    err = error_of(conn, "SELECT E.DEPTNO FROM EMP E NATURAL JOIN DEPT D")
    save("13_errors", err)
    assert err.startswith("ORA-25155")


def test_outer_join_condition_in_on_vs_where(conn):
    on_ = show(conn, """SELECT E.ENAME, D.DNAME FROM EMP E LEFT OUTER JOIN DEPT D
                        ON E.DEPTNO = D.DEPTNO AND D.LOC = '부산'
                        WHERE E.JOB IN ('MANAGER', 'SALES') ORDER BY E.EMPNO""", save_as="13_on_filter")
    where_ = show(conn, """SELECT E.ENAME, D.DNAME FROM EMP E LEFT OUTER JOIN DEPT D
                           ON E.DEPTNO = D.DEPTNO
                           WHERE E.JOB IN ('MANAGER', 'SALES') AND D.LOC = '부산' ORDER BY E.EMPNO""",
                  save_as="13_where_filter")
    assert (n(on_), n(where_)) == (6, 4)
