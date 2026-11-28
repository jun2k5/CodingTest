"""24편: 직접 만든 모의고사 중 SQL 결과를 묻는 문항의 정답을 Oracle에서 확인한다.

문항 번호는 글의 번호와 같다. 문제에 주어진 작은 표를 WITH 절로 그대로 재현한다.
"""
from sqld import show


def rows(conn, sql):
    return [l.split() for l in show(conn, sql).splitlines()[2:-1]]


def n(conn, sql):
    return len(rows(conn, sql))


T_V = "WITH T(V) AS (SELECT 10 FROM DUAL UNION ALL SELECT NULL FROM DUAL UNION ALL SELECT 20 FROM DUAL " \
      "UNION ALL SELECT NULL FROM DUAL UNION ALL SELECT 30 FROM DUAL) "


def test_q10_null_aggregates(conn):
    assert rows(conn, T_V + "SELECT COUNT(*), COUNT(V), AVG(V) FROM T") == [["5", "3", "20"]]


def test_q12_distinct_two_columns(conn):
    sql = """WITH T(A, B) AS (SELECT 1, 'x' FROM DUAL UNION ALL SELECT 1, 'x' FROM DUAL UNION ALL
                              SELECT 1, 'y' FROM DUAL UNION ALL SELECT 2, 'x' FROM DUAL UNION ALL
                              SELECT NULL, 'x' FROM DUAL UNION ALL SELECT NULL, 'x' FROM DUAL)
             SELECT DISTINCT A, B FROM T"""
    assert n(conn, sql) == 4


def test_q15_null_functions(conn):
    assert rows(conn, "SELECT NVL2(NULL, 'A', 'B'), NULLIF(5, 5), COALESCE(NULL, NULL, 3) FROM DUAL") \
        == [["B", "(null)", "3"]]


def test_q16_rounding_negative(conn):
    assert rows(conn, "SELECT CEIL(-2.5), FLOOR(2.5), ROUND(-2.5), TRUNC(-2.5) FROM DUAL") \
        == [["-2", "2", "-3", "-2"]]


def test_q17_add_months_end_of_month(conn):
    assert rows(conn, "SELECT ADD_MONTHS(DATE '2026-03-31', -1) FROM DUAL") == [["2026-02-28"]]


def test_q19_and_or_precedence(conn):
    sql = """WITH T(V) AS (SELECT LEVEL FROM DUAL CONNECT BY LEVEL <= 6)
             SELECT V FROM T WHERE V > 4 OR V < 3 AND V <> 1"""
    assert n(conn, sql) == 3


def test_q23_having_count(conn):
    sql = """WITH T(G, V) AS (SELECT 'A', 10 FROM DUAL UNION ALL SELECT 'A', 20 FROM DUAL UNION ALL
                              SELECT 'B', 30 FROM DUAL UNION ALL SELECT 'B', NULL FROM DUAL UNION ALL
                              SELECT 'C', NULL FROM DUAL)
             SELECT G, COUNT(V) FROM T GROUP BY G HAVING COUNT(*) >= 2 ORDER BY G"""
    assert rows(conn, sql) == [["A", "2"], ["B", "1"]]


def test_q26_count_variants(conn):
    sql = """WITH T(V) AS (SELECT 10 FROM DUAL UNION ALL SELECT 10 FROM DUAL UNION ALL
                           SELECT NULL FROM DUAL UNION ALL SELECT 20 FROM DUAL)
             SELECT COUNT(*), COUNT(V), COUNT(DISTINCT V) FROM T"""
    assert rows(conn, sql) == [["4", "3", "2"]]


AB = """WITH A(ID) AS (SELECT 1 FROM DUAL UNION ALL SELECT 2 FROM DUAL UNION ALL SELECT 3 FROM DUAL),
             B(ID) AS (SELECT 2 FROM DUAL UNION ALL SELECT 3 FROM DUAL UNION ALL SELECT 4 FROM DUAL) """


def test_q27_cross_join(conn):
    assert rows(conn, AB + "SELECT COUNT(*) FROM A CROSS JOIN B") == [["9"]]


def test_q29_join_counts(conn):
    got = [rows(conn, AB + f"SELECT COUNT(*) FROM A {j} JOIN B ON A.ID = B.ID")[0][0]
           for j in ("INNER", "LEFT OUTER", "FULL OUTER")]
    assert got == ["2", "3", "4"]


def test_q30_outer_join_on_vs_where(conn):
    base = """WITH A(ID) AS (SELECT 1 FROM DUAL UNION ALL SELECT 2 FROM DUAL UNION ALL SELECT 3 FROM DUAL),
                   B(ID, F) AS (SELECT 1, 'Y' FROM DUAL UNION ALL SELECT 2, 'N' FROM DUAL) """
    on_ = rows(conn, base + "SELECT COUNT(*) FROM A LEFT JOIN B ON A.ID = B.ID AND B.F = 'Y'")
    where_ = rows(conn, base + "SELECT COUNT(*) FROM A LEFT JOIN B ON A.ID = B.ID WHERE B.F = 'Y'")
    assert (on_, where_) == ([["3"]], [["1"]])


def test_q35_not_in_vs_not_exists(conn):
    base = """WITH D(NO) AS (SELECT 10 FROM DUAL UNION ALL SELECT 20 FROM DUAL UNION ALL SELECT 30 FROM DUAL),
                   E(NO) AS (SELECT 10 FROM DUAL UNION ALL SELECT NULL FROM DUAL) """
    a = rows(conn, base + "SELECT COUNT(*) FROM D WHERE NO NOT IN (SELECT NO FROM E)")
    b = rows(conn, base + "SELECT COUNT(*) FROM D WHERE NOT EXISTS (SELECT 1 FROM E WHERE E.NO = D.NO)")
    assert (a, b) == ([["0"]], [["2"]])


def test_q38_set_operators(conn):
    base = """WITH A(V) AS (SELECT 1 FROM DUAL UNION ALL SELECT 1 FROM DUAL UNION ALL SELECT 2 FROM DUAL
                            UNION ALL SELECT 3 FROM DUAL),
                   B(V) AS (SELECT 3 FROM DUAL UNION ALL SELECT 4 FROM DUAL) """
    got = [n(conn, base + f"SELECT V FROM A {op} SELECT V FROM B")
           for op in ("UNION ALL", "UNION", "INTERSECT", "MINUS")]
    assert got == [6, 4, 1, 2]


def test_q39_rollup_rows(conn):
    sql = """WITH T(A, B, V) AS (SELECT 'X', 1, 10 FROM DUAL UNION ALL SELECT 'X', 2, 20 FROM DUAL
                                 UNION ALL SELECT 'Y', 1, 30 FROM DUAL)
             SELECT A, B, SUM(V) FROM T GROUP BY ROLLUP (A, B)"""
    assert n(conn, sql) == 6


def test_q41_rank_functions(conn):
    sql = """WITH T(V) AS (SELECT 90 FROM DUAL UNION ALL SELECT 80 FROM DUAL UNION ALL SELECT 80 FROM DUAL
                           UNION ALL SELECT 70 FROM DUAL)
             SELECT V, RANK() OVER (ORDER BY V DESC), DENSE_RANK() OVER (ORDER BY V DESC)
             FROM T ORDER BY V DESC"""
    assert [r[1:] for r in rows(conn, sql)] == [["1", "1"], ["2", "2"], ["2", "2"], ["4", "3"]]


def test_q42_running_sum_with_ties(conn):
    sql = """WITH T(V) AS (SELECT 10 FROM DUAL UNION ALL SELECT 20 FROM DUAL UNION ALL SELECT 20 FROM DUAL
                           UNION ALL SELECT 30 FROM DUAL)
             SELECT V, SUM(V) OVER (ORDER BY V) FROM T ORDER BY V"""
    assert [r[1] for r in rows(conn, sql)] == ["10", "50", "50", "80"]


def test_q43_lag_with_default(conn):
    sql = """WITH T(D, V) AS (SELECT 1, 100 FROM DUAL UNION ALL SELECT 2, 200 FROM DUAL UNION ALL
                              SELECT 3, 300 FROM DUAL)
             SELECT D, LAG(V, 2, 0) OVER (ORDER BY D) FROM T ORDER BY D"""
    assert [r[1] for r in rows(conn, sql)] == ["0", "0", "100"]


def test_q46_where_vs_connect_by(conn):
    tree = """WITH T(ID, P, NAME) AS (SELECT 1, NULL, 'R' FROM DUAL UNION ALL SELECT 2, 1, 'A' FROM DUAL
                                      UNION ALL SELECT 3, 2, 'B' FROM DUAL UNION ALL SELECT 4, 1, 'C' FROM DUAL) """
    w = n(conn, tree + "SELECT NAME FROM T WHERE NAME <> 'A' START WITH P IS NULL CONNECT BY PRIOR ID = P")
    c = n(conn, tree + "SELECT NAME FROM T START WITH P IS NULL CONNECT BY PRIOR ID = P AND NAME <> 'A'")
    assert (w, c) == (3, 2)


def test_q48_regexp_substr(conn):
    assert rows(conn, r"SELECT REGEXP_SUBSTR('ab12cd345', '\d+', 1, 2) FROM DUAL") == [["345"]]


def test_q49_merge_counts(conn, db):
    cur = db.cursor()
    cur.execute("CREATE TABLE MOCK_TGT (ID NUMBER PRIMARY KEY, V NUMBER)")
    try:
        cur.execute("INSERT INTO MOCK_TGT VALUES (1, 0)")
        cur.execute("INSERT INTO MOCK_TGT VALUES (2, 0)")
        cur.execute("""MERGE INTO MOCK_TGT T
                       USING (SELECT 2 ID FROM DUAL UNION ALL SELECT 3 FROM DUAL UNION ALL SELECT 4 FROM DUAL) S
                       ON (T.ID = S.ID)
                       WHEN MATCHED THEN UPDATE SET T.V = 1
                       WHEN NOT MATCHED THEN INSERT (ID, V) VALUES (S.ID, 2)""")
        merged = cur.rowcount
        assert (merged, rows(db, "SELECT COUNT(*) FROM MOCK_TGT")) == (3, [["4"]])
    finally:
        db.rollback()
        cur.execute("DROP TABLE MOCK_TGT PURGE")


def test_q50_savepoint_then_ddl(conn, db):
    cur = db.cursor()
    cur.execute("CREATE TABLE MOCK_TCL (ID NUMBER)")
    try:
        cur.execute("INSERT INTO MOCK_TCL VALUES (1)")
        cur.execute("SAVEPOINT S1")
        cur.execute("INSERT INTO MOCK_TCL VALUES (2)")
        cur.execute("ROLLBACK TO S1")
        cur.execute("INSERT INTO MOCK_TCL VALUES (3)")
        cur.execute("CREATE TABLE MOCK_TCL2 (ID NUMBER)")      # DDL: 1, 3이 커밋된다
        cur.execute("INSERT INTO MOCK_TCL VALUES (4)")
        db.rollback()
        assert rows(db, "SELECT ID FROM MOCK_TCL ORDER BY ID") == [["1"], ["3"]]
    finally:
        cur.execute("DROP TABLE MOCK_TCL PURGE")
        cur.execute("DROP TABLE MOCK_TCL2 PURGE")
