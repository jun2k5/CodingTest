"""08편: 관계형 DB 개요와 SELECT."""
from sqld import error_of, save, show


def row1(out):
    return out.splitlines()[2].split()


def test_distinct_single_column(conn):
    out = show(conn, "SELECT DISTINCT JOB FROM EMP ORDER BY JOB", save_as="08_distinct")
    assert out.endswith("(5개 행)")


def test_distinct_applies_to_all_columns(conn):
    out = show(conn, "SELECT DISTINCT DEPTNO, JOB FROM EMP ORDER BY DEPTNO, JOB", save_as="08_distinct_multi")
    assert out.endswith("(8개 행)")


def test_alias_and_arithmetic(conn):
    show(conn, """SELECT ENAME AS "사원 이름", SAL * 12 AS 연봉, SAL * 12 + NVL(COMM, 0) AS 실수령
                  FROM EMP WHERE DEPTNO = 20 ORDER BY 연봉 DESC""", save_as="08_alias")


def test_concat_treats_null_as_empty(conn):
    out = show(conn, """SELECT ENAME || '(' || JOB || ')' AS EMP_JOB, 'A' || NULL || 'B' AS CONCAT_NULL,
                               1 + NULL AS PLUS_NULL
                        FROM EMP WHERE EMPNO = 1001""", save_as="08_concat")
    assert row1(out) == ["김대표(CEO)", "AB", "(null)"]


def test_empty_string_is_null_in_oracle(conn):
    out = show(conn, "SELECT CASE WHEN '' IS NULL THEN 'NULL이다' ELSE '빈 문자열' END AS RESULT FROM DUAL",
               save_as="08_empty_string")
    assert row1(out) == ["NULL이다"]


def test_operator_precedence(conn):
    out = show(conn, "SELECT 10 + 2 * 3 AS A, (10 + 2) * 3 AS B, 10 - 4 / 2 AS C FROM DUAL", save_as="08_precedence")
    assert row1(out) == ["16", "36", "8"]


def test_alias_cannot_be_used_in_where(conn):
    err = error_of(conn, "SELECT SAL * 12 AS ANNUAL FROM EMP WHERE ANNUAL > 50000")
    save("08_errors", err)
    assert err.startswith("ORA-00904")


def test_alias_can_be_used_in_order_by(conn):
    out = show(conn, "SELECT ENAME, SAL * 12 AS ANNUAL FROM EMP WHERE DEPTNO = 30 ORDER BY ANNUAL DESC")
    assert out.splitlines()[2].startswith("최인사")
