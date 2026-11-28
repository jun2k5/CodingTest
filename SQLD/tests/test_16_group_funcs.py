"""16편: 그룹 함수 - ROLLUP, CUBE, GROUPING SETS, GROUPING."""
from sqld import show

BASE = "FROM EMP WHERE DEPTNO IN (20, 30)"


def n(out):
    return int(out.splitlines()[-1].strip("()개 행"))


def test_rollup(conn):
    out = show(conn, f"""SELECT DEPTNO, JOB, COUNT(*) AS CNT, SUM(SAL) AS SUM_SAL {BASE}
                         GROUP BY ROLLUP (DEPTNO, JOB) ORDER BY DEPTNO, JOB""", save_as="16_rollup")
    assert n(out) == 7


def test_rollup_order_matters(conn):
    a = n(show(conn, f"SELECT DEPTNO, JOB, COUNT(*) {BASE} GROUP BY ROLLUP (DEPTNO, JOB)"))
    b = n(show(conn, f"SELECT DEPTNO, JOB, COUNT(*) {BASE} GROUP BY ROLLUP (JOB, DEPTNO)"))
    assert (a, b) == (7, 8)


def test_cube(conn):
    out = show(conn, f"""SELECT DEPTNO, JOB, COUNT(*) AS CNT, SUM(SAL) AS SUM_SAL {BASE}
                         GROUP BY CUBE (DEPTNO, JOB) ORDER BY DEPTNO, JOB""", save_as="16_cube")
    assert n(out) == 10


def test_grouping_sets(conn):
    out = show(conn, f"""SELECT DEPTNO, JOB, COUNT(*) AS CNT {BASE}
                         GROUP BY GROUPING SETS (DEPTNO, JOB) ORDER BY DEPTNO, JOB""", save_as="16_grouping_sets")
    assert n(out) == 5


def test_grouping_function_labels_subtotals(conn):
    out = show(conn, f"""SELECT CASE GROUPING(DEPTNO) WHEN 1 THEN '전체' ELSE TO_CHAR(DEPTNO) END AS DEPT,
                                CASE GROUPING(JOB) WHEN 1 THEN '소계' ELSE JOB END AS JOB,
                                GROUPING(DEPTNO) AS G_D, GROUPING(JOB) AS G_J, SUM(SAL) AS SUM_SAL {BASE}
                         GROUP BY ROLLUP (DEPTNO, JOB) ORDER BY G_D, DEPTNO, G_J, JOB""",
               save_as="16_grouping")
    assert out.splitlines()[-2].split() == ["전체", "소계", "1", "1", "22500"]


def test_rollup_equals_grouping_sets_expansion(conn):
    a = show(conn, f"SELECT DEPTNO, JOB, SUM(SAL) S {BASE} GROUP BY ROLLUP (DEPTNO, JOB) ORDER BY 1, 2, 3")
    b = show(conn, f"""SELECT DEPTNO, JOB, SUM(SAL) S {BASE}
                       GROUP BY GROUPING SETS ((DEPTNO, JOB), (DEPTNO), ()) ORDER BY 1, 2, 3""")
    assert a == b
