"""09편: 단일행 함수 - 문자·숫자·날짜·변환·NULL 관련·CASE/DECODE."""
from sqld import show


def r(out):
    return out.splitlines()[2].split()


def test_character_functions(conn):
    show(conn, """SELECT UPPER('sqld') AS UP, LOWER('SQLD') AS LO, INITCAP('sql developer') AS IC,
                         SUBSTR('DATABASE', 3, 4) AS SUB, SUBSTR('DATABASE', -4) AS SUB_NEG,
                         INSTR('DATABASE', 'A') AS INS, INSTR('DATABASE', 'A', 1, 3) AS INS3
                  FROM DUAL""", save_as="09_char")


def test_length_counts_characters_not_bytes(conn):
    out = show(conn, "SELECT LENGTH('개발팀') AS LEN, LENGTHB('개발팀') AS LENB, LENGTH('SQL') AS LEN_EN FROM DUAL",
               save_as="09_length")
    assert r(out) == ["3", "9", "3"]


def test_pad_trim_replace(conn):
    show(conn, """SELECT LPAD('7', 3, '0') AS LP, RPAD('AB', 5, '*') AS RP,
                         TRIM('  SQL  ') AS TR, LTRIM('xxSQLxx', 'x') AS LT, RTRIM('xxSQLxx', 'x') AS RT,
                         TRIM('x' FROM 'xxSQLxx') AS TR_X, REPLACE('A-B-C', '-') AS REP
                  FROM DUAL""", save_as="09_pad_trim")


def test_number_functions(conn):
    out = show(conn, """SELECT ROUND(123.456, 1) AS R1, ROUND(123.456, -1) AS R_1, TRUNC(123.456, 1) AS T1,
                               CEIL(-1.2) AS CE, FLOOR(-1.2) AS FL, MOD(10, 3) AS MD, ABS(-5) AS AB, SIGN(-5) AS SG
                        FROM DUAL""", save_as="09_number")
    assert r(out) == ["123.5", "120", "123.4", "-1", "-2", "1", "5", "-1"]


def test_date_arithmetic(conn):
    out = show(conn, """SELECT DATE '2026-11-23' + 7 AS PLUS7,
                               DATE '2026-12-25' - DATE '2026-11-23' AS DIFF_DAYS,
                               ADD_MONTHS(DATE '2026-01-31', 1) AS ADD_M,
                               MONTHS_BETWEEN(DATE '2026-11-23', DATE '2026-05-23') AS MB,
                               LAST_DAY(DATE '2028-02-10') AS LD,
                               EXTRACT(YEAR FROM DATE '2026-11-23') AS YR
                        FROM DUAL""", save_as="09_date")
    assert r(out) == ["2026-11-30", "32", "2026-02-28", "6", "2028-02-29", "2026"]


def test_conversion_functions(conn):
    show(conn, """SELECT TO_CHAR(DATE '2026-11-23', 'YYYY"년" MM"월" DD"일"') AS TC_DATE,
                         TO_CHAR(1234567, '9,999,999') AS TC_NUM,
                         TO_NUMBER('123') + 1 AS TN,
                         TO_DATE('20261123', 'YYYYMMDD') AS TD
                  FROM DUAL""", save_as="09_convert")


def test_null_functions(conn):
    out = show(conn, """SELECT ENAME, COMM, NVL(COMM, 0) AS NVL_, NVL2(COMM, '있음', '없음') AS NVL2_,
                               NULLIF(COMM, 0) AS NULLIF_, COALESCE(COMM, MGR, 0) AS COALESCE_
                        FROM EMP WHERE EMPNO IN (1001, 1008, 1009) ORDER BY EMPNO""", save_as="09_null_funcs")
    lines = [l.split() for l in out.splitlines()[2:5]]
    assert lines[0] == ["김대표", "(null)", "0", "없음", "(null)", "0"]
    assert lines[2] == ["장판매", "0", "0", "있음", "(null)", "0"]


def test_case_and_decode(conn):
    show(conn, """SELECT ENAME, SAL,
                         CASE WHEN SAL >= 5000 THEN '고액' WHEN SAL >= 3500 THEN '중간' ELSE '기본' END AS GRADE,
                         CASE DEPTNO WHEN 10 THEN '개발' WHEN 20 THEN '영업' ELSE '기타' END AS SIMPLE_CASE,
                         DECODE(DEPTNO, 10, '개발', 20, '영업', '기타') AS DEC
                  FROM EMP WHERE EMPNO IN (1002, 1007, 1010, 1012) ORDER BY EMPNO""", save_as="09_case")


def test_case_without_else_returns_null(conn):
    out = show(conn, "SELECT CASE WHEN 1 = 2 THEN 'X' END AS NO_ELSE FROM DUAL")
    assert r(out) == ["(null)"]


def test_practice_q1_negative_rounding(conn):
    out = show(conn, "SELECT CEIL(-3.7) A, FLOOR(-3.7) B, ROUND(-3.7) C, TRUNC(-3.7) D FROM DUAL")
    assert r(out) == ["-3", "-4", "-4", "-3"]


def test_practice_q2_nvl2_equals_nvl_of_sum(conn):
    out = show(conn, "SELECT COUNT(*) AS DIFF FROM EMP WHERE NVL2(COMM, SAL + COMM, SAL) <> NVL(SAL + COMM, SAL)")
    assert r(out) == ["0"]


def test_practice_q3_substr_instr(conn):
    out = show(conn, "SELECT SUBSTR('SQLDEVELOPER', -5, 3) || INSTR('SQLDEVELOPER', 'E', 1, 2) AS R FROM DUAL")
    assert r(out) == ["LOP7"]
