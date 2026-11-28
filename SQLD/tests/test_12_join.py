"""12편: 조인(EQUI·NON-EQUI·3개 테이블)과 Oracle (+) 외부 조인."""
from sqld import error_of, save, show


def rows(out):
    return int(out.splitlines()[-1].strip("()개 행"))


def test_equi_join_drops_unmatched(conn):
    out = show(conn, """SELECT E.ENAME, D.DNAME FROM EMP E, DEPT D
                        WHERE E.DEPTNO = D.DEPTNO AND D.DEPTNO IN (20, 30) ORDER BY E.EMPNO""", save_as="12_equi")
    total = show(conn, "SELECT COUNT(*) AS C FROM EMP E, DEPT D WHERE E.DEPTNO = D.DEPTNO")
    assert total.splitlines()[2].strip() == "11"       # 부서 없는 오신입이 빠진다
    assert rows(out) == 6


def test_non_equi_join_with_between(conn):
    out = show(conn, """SELECT E.ENAME, E.SAL, S.GRADE FROM EMP E, SALGRADE S
                        WHERE E.SAL BETWEEN S.LOSAL AND S.HISAL AND E.DEPTNO = 20 ORDER BY E.SAL DESC, E.ENAME""",
               save_as="12_non_equi")
    assert rows(out) == 4


def test_three_table_join(conn):
    show(conn, """SELECT E.ENAME, D.DNAME, S.GRADE FROM EMP E, DEPT D, SALGRADE S
                  WHERE E.DEPTNO = D.DEPTNO AND E.SAL BETWEEN S.LOSAL AND S.HISAL AND S.GRADE >= 4
                  ORDER BY S.GRADE DESC, E.ENAME""", save_as="12_three_tables")


def test_oracle_outer_join_keeps_emp_without_dept(conn):
    out = show(conn, """SELECT E.ENAME, D.DNAME FROM EMP E, DEPT D
                        WHERE E.DEPTNO = D.DEPTNO(+) AND (E.DEPTNO IS NULL OR E.DEPTNO = 30) ORDER BY E.EMPNO""",
               save_as="12_outer_emp")
    assert out.splitlines()[-2].split() == ["오신입", "(null)"]


def test_oracle_outer_join_keeps_dept_without_emp(conn):
    out = show(conn, """SELECT D.DEPTNO, D.DNAME, COUNT(E.EMPNO) AS CNT FROM EMP E, DEPT D
                        WHERE E.DEPTNO(+) = D.DEPTNO GROUP BY D.DEPTNO, D.DNAME ORDER BY D.DEPTNO""",
               save_as="12_outer_dept")
    assert out.splitlines()[-2].split() == ["40", "기획팀", "0"]


def test_plus_on_both_sides_is_error(conn):
    err = error_of(conn, "SELECT * FROM EMP E, DEPT D WHERE E.DEPTNO(+) = D.DEPTNO(+)")
    save("12_errors", err)
    assert err.startswith("ORA-01468")


def test_missing_join_condition_makes_cartesian_product(conn):
    out = show(conn, "SELECT COUNT(*) AS CNT FROM EMP, DEPT", save_as="12_cartesian")
    assert out.splitlines()[2].strip() == "48"          # 12 × 4
