"""10편: WHERE 절."""
from sqld import show


def cnt(conn, where):
    return int(show(conn, f"SELECT COUNT(*) AS C FROM EMP WHERE {where}").splitlines()[2])


def test_between_includes_both_ends(conn):
    out = show(conn, "SELECT ENAME, SAL FROM EMP WHERE SAL BETWEEN 3000 AND 3500 ORDER BY SAL, EMPNO",
               save_as="10_between")
    assert out.endswith("(5개 행)")


def test_in_and_like(conn):
    show(conn, """SELECT ENAME, JOB FROM EMP
                  WHERE JOB IN ('HR', 'CEO') OR ENAME LIKE '_자%' ORDER BY EMPNO""", save_as="10_in_like")


def test_like_escape(conn):
    out = show(conn, r"""SELECT COUNT(CASE WHEN '50%할인' LIKE '%\%%' ESCAPE '\' THEN 1 END) AS ESC_MATCH,
                                COUNT(CASE WHEN '50할인' LIKE '%\%%' ESCAPE '\' THEN 1 END) AS ESC_NO
                         FROM DUAL""", save_as="10_escape")
    assert out.splitlines()[2].split() == ["1", "0"]


def test_and_before_or(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM EMP WHERE DEPTNO = 10 OR DEPTNO = 20 AND SAL >= 5000) AS NO_PAREN,
        (SELECT COUNT(*) FROM EMP WHERE (DEPTNO = 10 OR DEPTNO = 20) AND SAL >= 5000) AS PAREN
        FROM DUAL""", save_as="10_precedence")
    assert out.splitlines()[2].split() == ["6", "3"]


def test_not_in_with_null_returns_nothing(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM EMP WHERE DEPTNO NOT IN (10, 20))       AS NOT_IN,
        (SELECT COUNT(*) FROM EMP WHERE DEPTNO NOT IN (10, 20, NULL)) AS NOT_IN_NULL,
        (SELECT COUNT(*) FROM EMP WHERE DEPTNO IN (10, 20, NULL))     AS IN_NULL
        FROM DUAL""", save_as="10_not_in_null")
    assert out.splitlines()[2].split() == ["2", "0", "9"]


def test_negation_operators_are_equivalent(conn):
    assert cnt(conn, "DEPTNO != 10") == cnt(conn, "DEPTNO <> 10") == cnt(conn, "DEPTNO ^= 10") \
        == cnt(conn, "NOT DEPTNO = 10") == 6


def test_char_comparison_pads_blanks(conn):
    out = show(conn, """SELECT
        CASE WHEN CAST('AB' AS CHAR(5)) = CAST('AB  ' AS CHAR(5)) THEN '같다' ELSE '다르다' END AS CHAR_CMP,
        CASE WHEN CAST('AB' AS VARCHAR2(5)) = CAST('AB  ' AS VARCHAR2(5)) THEN '같다' ELSE '다르다' END AS VARCHAR_CMP
        FROM DUAL""", save_as="10_char_compare")
    assert out.splitlines()[2].split() == ["같다", "다르다"]


def test_rownum_filter(conn):
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM EMP WHERE ROWNUM <= 3) AS LE3,
        (SELECT COUNT(*) FROM EMP WHERE ROWNUM = 1)  AS EQ1,
        (SELECT COUNT(*) FROM EMP WHERE ROWNUM = 2)  AS EQ2,
        (SELECT COUNT(*) FROM EMP WHERE ROWNUM > 1)  AS GT1
        FROM DUAL""", save_as="10_rownum")
    assert out.splitlines()[2].split() == ["3", "1", "0", "0"]
