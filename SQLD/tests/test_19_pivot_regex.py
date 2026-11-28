"""19편: PIVOT·UNPIVOT, 정규 표현식."""
from sqld import show


def lines(out):
    return [l.split() for l in out.splitlines()[2:-1]]


def test_pivot(conn):
    out = show(conn, """SELECT * FROM (SELECT JOB, DEPTNO, SAL FROM EMP WHERE DEPTNO IS NOT NULL)
                        PIVOT (SUM(SAL) FOR DEPTNO IN (10 AS D10, 20 AS D20, 30 AS D30))
                        ORDER BY JOB""", save_as="19_pivot")
    assert lines(out)[3] == ["MANAGER", "6000", "5500", "5000"]


def test_pivot_equals_case_aggregation(conn):
    a = show(conn, """SELECT * FROM (SELECT JOB, DEPTNO, SAL FROM EMP WHERE DEPTNO IS NOT NULL)
                      PIVOT (SUM(SAL) FOR DEPTNO IN (10 AS D10, 20 AS D20, 30 AS D30)) ORDER BY JOB""")
    b = show(conn, """SELECT JOB, SUM(CASE WHEN DEPTNO = 10 THEN SAL END) AS D10,
                             SUM(CASE WHEN DEPTNO = 20 THEN SAL END) AS D20,
                             SUM(CASE WHEN DEPTNO = 30 THEN SAL END) AS D30
                      FROM EMP WHERE DEPTNO IS NOT NULL GROUP BY JOB ORDER BY JOB""", save_as="19_case_pivot")
    assert a == b


def test_unpivot(conn):
    out = show(conn, """SELECT EMPNO, ITEM, AMOUNT FROM (SELECT EMPNO, SAL, COMM FROM EMP WHERE DEPTNO = 20)
                        UNPIVOT (AMOUNT FOR ITEM IN (SAL AS '급여', COMM AS '수당'))
                        ORDER BY EMPNO, ITEM""", save_as="19_unpivot")
    assert len(lines(out)) == 7        # COMM이 NULL인 박영업의 수당 행은 빠진다


def test_unpivot_include_nulls(conn):
    out = show(conn, """SELECT COUNT(*) AS CNT FROM (SELECT EMPNO, SAL, COMM FROM EMP WHERE DEPTNO = 20)
                        UNPIVOT INCLUDE NULLS (AMOUNT FOR ITEM IN (SAL AS '급여', COMM AS '수당'))""")
    assert out.splitlines()[2].strip() == "8"


def test_regexp_functions(conn):
    out = show(conn, r"""SELECT REGEXP_SUBSTR('주문 A-123, B-45', '[A-Z]-\d+')        AS SUB1,
                                REGEXP_SUBSTR('주문 A-123, B-45', '[A-Z]-\d+', 1, 2)  AS SUB2,
                                REGEXP_REPLACE('010-1234-5678', '\d{4}$', '****')    AS MASK,
                                REGEXP_INSTR('abc123', '\d')                         AS POS,
                                REGEXP_COUNT('a1b22c333', '\d+')                     AS CNT
                         FROM DUAL""", save_as="19_regexp")
    assert lines(out)[0] == ["A-123", "B-45", "010-1234-****", "4", "3"]


def test_regexp_like_filters_rows(conn):
    out = show(conn, """SELECT ENAME, JOB FROM EMP WHERE REGEXP_LIKE(JOB, '^(DEV|HR)$') ORDER BY EMPNO""",
               save_as="19_regexp_like")
    assert len(lines(out)) == 5


def test_regexp_greedy_vs_lazy(conn):
    out = show(conn, """SELECT REGEXP_SUBSTR('<b>굵게</b>', '<.+>') AS GREEDY,
                               REGEXP_SUBSTR('<b>굵게</b>', '<.+?>') AS LAZY FROM DUAL""", save_as="19_greedy")
    assert lines(out)[0] == ["<b>굵게</b>", "<b>"]


def test_practice_q1_second_number_chunk(conn):
    out = show(conn, "SELECT REGEXP_SUBSTR('A1B22C333', '[0-9]+', 1, 2) AS R FROM DUAL")
    assert lines(out)[0] == ["22"]


def test_practice_q2_phone_pattern(conn):
    out = show(conn, r"""SELECT
        CASE WHEN REGEXP_LIKE('010-1234-5678', '^010-\d{4}-\d{4}$') THEN 1 ELSE 0 END AS OK1,
        CASE WHEN REGEXP_LIKE('010-123-5678', '^010-\d{4}-\d{4}$') THEN 1 ELSE 0 END AS OK2
        FROM DUAL""")
    assert lines(out)[0] == ["1", "0"]
