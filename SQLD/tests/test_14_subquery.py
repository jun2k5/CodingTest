"""14편: 서브쿼리와 뷰."""
from sqld import error_of, save, show


def n(out):
    return int(out.splitlines()[-1].strip("()개 행"))


def one(conn, sql):
    return show(conn, sql).splitlines()[2].split()


def test_single_row_subquery(conn):
    out = show(conn, """SELECT ENAME, SAL FROM EMP WHERE SAL > (SELECT AVG(SAL) FROM EMP) ORDER BY SAL DESC""",
               save_as="14_single_row")
    assert n(out) == 5          # 평균 4375 초과


def test_single_row_operator_with_multi_row_result_is_error(conn):
    err = error_of(conn, "SELECT ENAME FROM EMP WHERE SAL = (SELECT SAL FROM EMP WHERE DEPTNO = 30)")
    save("14_errors", err)
    assert err.startswith("ORA-01427")


def test_any_and_all(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM EMP WHERE SAL > ALL (SELECT SAL FROM EMP WHERE DEPTNO = 20)) AS GT_ALL,
        (SELECT COUNT(*) FROM EMP WHERE SAL > ANY (SELECT SAL FROM EMP WHERE DEPTNO = 20)) AS GT_ANY,
        (SELECT COUNT(*) FROM EMP WHERE SAL IN (SELECT SAL FROM EMP WHERE DEPTNO = 20))    AS IN_
        FROM DUAL""", save_as="14_any_all")
    assert out.splitlines()[2].split() == ["2", "11", "5"]


def test_multi_column_subquery(conn):
    out = show(conn, """SELECT DEPTNO, ENAME, SAL FROM EMP
                        WHERE (DEPTNO, SAL) IN (SELECT DEPTNO, MAX(SAL) FROM EMP GROUP BY DEPTNO)
                        ORDER BY DEPTNO""", save_as="14_multi_column")
    assert n(out) == 3          # 부서 NULL 그룹은 IN 비교에서 빠진다


def test_correlated_subquery(conn):
    out = show(conn, """SELECT E1.DEPTNO, E1.ENAME, E1.SAL FROM EMP E1
                        WHERE E1.SAL > (SELECT AVG(E2.SAL) FROM EMP E2 WHERE E2.DEPTNO = E1.DEPTNO)
                        ORDER BY E1.DEPTNO, E1.SAL DESC""", save_as="14_correlated")
    assert n(out) == 4


def test_exists_and_not_exists(conn):
    out = show(conn, """SELECT D.DEPTNO, D.DNAME,
                               CASE WHEN EXISTS (SELECT 1 FROM EMP E WHERE E.DEPTNO = D.DEPTNO)
                                    THEN '있음' ELSE '없음' END AS HAS_EMP
                        FROM DEPT D ORDER BY D.DEPTNO""", save_as="14_exists")
    assert out.splitlines()[-2].split() == ["40", "기획팀", "없음"]


def test_not_in_subquery_with_null_vs_not_exists(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM DEPT D WHERE D.DEPTNO NOT IN (SELECT E.DEPTNO FROM EMP E)) AS NOT_IN,
        (SELECT COUNT(*) FROM DEPT D WHERE NOT EXISTS (SELECT 1 FROM EMP E WHERE E.DEPTNO = D.DEPTNO)) AS NOT_EXISTS
        FROM DUAL""", save_as="14_not_in_vs_not_exists")
    assert out.splitlines()[2].split() == ["0", "1"]


def test_scalar_subquery(conn):
    out = show(conn, """SELECT ENAME, (SELECT DNAME FROM DEPT D WHERE D.DEPTNO = E.DEPTNO) AS DNAME
                        FROM EMP E WHERE EMPNO IN (1011, 1012) ORDER BY EMPNO""", save_as="14_scalar")
    assert out.splitlines()[3].split() == ["오신입", "(null)"]


def test_inline_view(conn):
    show(conn, """SELECT D.DNAME, T.CNT FROM DEPT D,
                         (SELECT DEPTNO, COUNT(*) AS CNT FROM EMP GROUP BY DEPTNO) T
                  WHERE D.DEPTNO = T.DEPTNO ORDER BY T.CNT DESC""", save_as="14_inline_view")


def test_view_create_use_drop(conn):
    cur = conn.cursor()
    cur.execute("""CREATE OR REPLACE VIEW V_EMP_PUBLIC AS
                   SELECT EMPNO, ENAME, JOB, DEPTNO FROM EMP""")       # 급여·수당은 숨긴다
    try:
        out = show(conn, "SELECT COUNT(*) AS CNT FROM V_EMP_PUBLIC WHERE DEPTNO = 10")
        assert out.splitlines()[2].strip() == "5"
        err = error_of(conn, "SELECT SAL FROM V_EMP_PUBLIC")
        save("14_errors", err)
        assert err.startswith("ORA-00904")
    finally:
        cur.execute("DROP VIEW V_EMP_PUBLIC")
