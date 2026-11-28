"""11편: 집계 함수, GROUP BY, HAVING, ORDER BY와 실행 순서."""
from sqld import error_of, save, show


def test_group_by_dept(conn):
    out = show(conn, """SELECT DEPTNO, COUNT(*) AS CNT, SUM(SAL) AS SUM_SAL, MAX(SAL) AS MAX_SAL,
                               ROUND(AVG(SAL)) AS AVG_SAL
                        FROM EMP GROUP BY DEPTNO ORDER BY DEPTNO""", save_as="11_group")
    assert out.endswith("(4개 행)")          # NULL 부서도 하나의 그룹이 된다


def test_having_filters_groups(conn):
    out = show(conn, """SELECT DEPTNO, COUNT(*) AS CNT FROM EMP
                        WHERE SAL >= 3000
                        GROUP BY DEPTNO HAVING COUNT(*) >= 2 ORDER BY DEPTNO""", save_as="11_having")
    assert [l.split() for l in out.splitlines()[2:-1]] == [["10", "5"], ["20", "3"], ["30", "2"]]


def test_count_distinct(conn):
    out = show(conn, "SELECT COUNT(JOB) AS CNT_JOB, COUNT(DISTINCT JOB) AS CNT_DISTINCT FROM EMP",
               save_as="11_count_distinct")
    assert out.splitlines()[2].split() == ["12", "5"]


def test_having_without_group_by(conn):
    out = show(conn, "SELECT SUM(SAL) AS TOTAL FROM EMP HAVING SUM(SAL) > 50000")
    assert out.endswith("(1개 행)")


def test_order_by_nulls_last_in_oracle_asc(conn):
    out = show(conn, """SELECT ENAME, COMM FROM EMP WHERE DEPTNO IN (20, 30) ORDER BY COMM, ENAME""",
               save_as="11_order_nulls")
    assert out.splitlines()[2].split() == ["장판매", "0"]   # NULL은 가장 큰 값으로 취급 → 오름차순에서 마지막


def test_order_by_desc_puts_nulls_first(conn):
    out = show(conn, "SELECT ENAME, COMM FROM EMP WHERE DEPTNO = 20 ORDER BY COMM DESC, ENAME")
    assert out.splitlines()[2].split() == ["박영업", "(null)"]


def test_order_by_position_and_unselected_column(conn):
    show(conn, """SELECT ENAME, SAL FROM EMP WHERE DEPTNO = 10
                  ORDER BY 2 DESC, HIREDATE""", save_as="11_order_position")


def test_non_grouped_column_in_select_is_error(conn):
    err = error_of(conn, "SELECT DEPTNO, ENAME, COUNT(*) FROM EMP GROUP BY DEPTNO")
    save("11_errors", err)
    assert err.startswith("ORA-00979")


def test_aggregate_in_where_is_error(conn):
    err = error_of(conn, "SELECT DEPTNO FROM EMP WHERE COUNT(*) > 2 GROUP BY DEPTNO")
    save("11_errors", err)
    assert err.startswith("ORA-00934")


def test_order_by_can_use_column_not_in_group_by_only_if_aggregate(conn):
    err = error_of(conn, "SELECT DEPTNO, COUNT(*) FROM EMP GROUP BY DEPTNO ORDER BY SAL")
    save("11_errors", err)
    assert err.startswith("ORA-00979")
