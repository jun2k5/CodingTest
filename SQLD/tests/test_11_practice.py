"""11~13편 연습 문제 정답 확인."""
from sqld import show


def one(conn, sql):
    return show(conn, sql).splitlines()[2].split()


def rows(conn, sql):
    return int(show(conn, sql).splitlines()[-1].strip("()개 행"))


def test_q11_count_variants(conn):
    assert one(conn, "SELECT COUNT(*), COUNT(COMM), COUNT(DISTINCT DEPTNO) FROM EMP") == ["12", "3", "3"]


def test_q11_having_result_rows(conn):
    assert rows(conn, """SELECT DEPTNO, COUNT(*) FROM EMP WHERE SAL >= 3000
                         GROUP BY DEPTNO HAVING COUNT(*) >= 2""") == 3


def test_q11_sum_of_avg(conn):
    # 부서별 평균 급여 중 가장 큰 값
    assert one(conn, "SELECT MAX(AVG(SAL)) FROM EMP GROUP BY DEPTNO") == ["5400"]


def test_q12_oracle_outer_join_keeps_all_emp(conn):
    assert one(conn, "SELECT COUNT(*) FROM EMP E, DEPT D WHERE E.DEPTNO = D.DEPTNO(+)") == ["12"]


def test_q12_salgrade_of_3000(conn):
    assert one(conn, "SELECT GRADE FROM SALGRADE WHERE 3000 BETWEEN LOSAL AND HISAL") == ["2"]


def test_q13_left_join_with_where_on_right_table(conn):
    # WHERE에 오른쪽 테이블 조건을 두면 사실상 내부 조인이 된다
    assert one(conn, """SELECT COUNT(*) FROM EMP E LEFT OUTER JOIN DEPT D ON E.DEPTNO = D.DEPTNO
                        WHERE D.LOC = '서울'""") == ["7"]
    assert one(conn, """SELECT COUNT(*) FROM EMP E LEFT OUTER JOIN DEPT D
                        ON E.DEPTNO = D.DEPTNO AND D.LOC = '서울'""") == ["12"]
