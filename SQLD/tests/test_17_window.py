"""17편: 윈도우 함수."""
from sqld import show


def lines(out):
    return [l.split() for l in out.splitlines()[2:-1]]


def test_rank_dense_rank_row_number(conn):
    out = show(conn, """SELECT ENAME, SAL,
                               RANK() OVER (ORDER BY SAL DESC) AS RNK,
                               DENSE_RANK() OVER (ORDER BY SAL DESC) AS DRNK,
                               ROW_NUMBER() OVER (ORDER BY SAL DESC, EMPNO) AS RN
                        FROM EMP WHERE SAL BETWEEN 2800 AND 3500 ORDER BY SAL DESC, EMPNO""", save_as="17_rank")
    assert [l[2:] for l in lines(out)] == [["1", "1", "1"], ["2", "2", "2"], ["3", "3", "3"],
                                         ["3", "3", "4"], ["3", "3", "5"], ["6", "4", "6"]]


def test_partition_by(conn):
    show(conn, """SELECT DEPTNO, ENAME, SAL, RANK() OVER (PARTITION BY DEPTNO ORDER BY SAL DESC) AS DEPT_RNK
                  FROM EMP WHERE DEPTNO IN (20, 30) ORDER BY DEPTNO, DEPT_RNK, ENAME""", save_as="17_partition")


def test_running_sum_range_vs_rows(conn):
    out = show(conn, """SELECT ENAME, SAL,
                               SUM(SAL) OVER (ORDER BY SAL) AS RANGE_SUM,
                               SUM(SAL) OVER (ORDER BY SAL, EMPNO ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ROWS_SUM
                        FROM EMP WHERE DEPTNO = 20 ORDER BY SAL, EMPNO""", save_as="17_running_sum")
    assert [l[2:] for l in lines(out)] == [["2800", "2800"], ["8800", "5800"], ["8800", "8800"], ["14300", "14300"]]


def test_aggregate_over_partition_keeps_rows(conn):
    show(conn, """SELECT DEPTNO, ENAME, SAL, SUM(SAL) OVER (PARTITION BY DEPTNO) AS DEPT_SUM,
                         ROUND(RATIO_TO_REPORT(SAL) OVER (PARTITION BY DEPTNO), 2) AS RATIO
                  FROM EMP WHERE DEPTNO = 30 ORDER BY SAL DESC""", save_as="17_partition_sum")


def test_lag_lead_first_last_value(conn):
    out = show(conn, """SELECT ENAME, SAL,
                               LAG(SAL) OVER (ORDER BY HIREDATE) AS PREV_SAL,
                               LEAD(ENAME, 1, '없음') OVER (ORDER BY HIREDATE) AS NEXT_EMP,
                               FIRST_VALUE(ENAME) OVER (ORDER BY HIREDATE) AS FIRST_EMP,
                               LAST_VALUE(ENAME) OVER (ORDER BY HIREDATE) AS LAST_DEFAULT,
                               LAST_VALUE(ENAME) OVER (ORDER BY HIREDATE
                                   ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS LAST_FULL
                        FROM EMP WHERE DEPTNO = 30 OR EMPNO = 1001 ORDER BY HIREDATE""", save_as="17_lag_lead")
    rows = lines(out)
    assert rows[0][2] == "(null)" and rows[-1][3] == "없음"
    assert [r[5] for r in rows] == ["김대표", "최인사", "한채용"]      # 기본 범위: 현재 행까지
    assert [r[6] for r in rows] == ["한채용", "한채용", "한채용"]


def test_ntile_percent_rank_cume_dist(conn):
    show(conn, """SELECT ENAME, SAL, NTILE(2) OVER (ORDER BY SAL DESC) AS NT,
                         ROUND(PERCENT_RANK() OVER (ORDER BY SAL DESC), 2) AS PR,
                         ROUND(CUME_DIST() OVER (ORDER BY SAL DESC), 2) AS CD
                  FROM EMP WHERE DEPTNO = 20 ORDER BY SAL DESC, EMPNO""", save_as="17_ntile")


def test_practice_dense_rank_of_3000(conn):
    out = show(conn, """SELECT DISTINCT DENSE_RANK() OVER (ORDER BY SAL DESC) AS DR, RANK() OVER (ORDER BY SAL DESC) AS R
                        FROM EMP WHERE SAL = 3000 OR SAL > 3000""")
    # 9000·6000·5500·5000·4500·4000·3500·3200·3000 → 3000은 DENSE_RANK 9, RANK 9
    assert ["9", "9"] in lines(out)


def test_practice_rank_functions_on_literals(conn):
    out = show(conn, """SELECT V, RANK() OVER (ORDER BY V DESC) R, DENSE_RANK() OVER (ORDER BY V DESC) D,
                               ROW_NUMBER() OVER (ORDER BY V DESC, ROWNUM) N
                        FROM (SELECT 100 V FROM DUAL UNION ALL SELECT 90 FROM DUAL
                              UNION ALL SELECT 90 FROM DUAL UNION ALL SELECT 80 FROM DUAL)""")
    assert [l[1:] for l in lines(out)] == [["1", "1", "1"], ["2", "2", "2"], ["2", "2", "3"], ["4", "3", "4"]]
