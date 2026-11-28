"""15편: 집합 연산자."""
from sqld import error_of, save, show

D10 = "SELECT JOB FROM EMP WHERE DEPTNO = 10"
D20 = "SELECT JOB FROM EMP WHERE DEPTNO = 20"


def n(out):
    return int(out.splitlines()[-1].strip("()개 행"))


def test_set_operator_counts(conn):
    out = show(conn, f"""SELECT
        (SELECT COUNT(*) FROM ({D10} UNION {D20}))     AS UNION_,
        (SELECT COUNT(*) FROM ({D10} UNION ALL {D20})) AS UNION_ALL_,
        (SELECT COUNT(*) FROM ({D10} INTERSECT {D20})) AS INTERSECT_,
        (SELECT COUNT(*) FROM ({D10} MINUS {D20}))     AS MINUS_
        FROM DUAL""", save_as="15_counts")
    assert out.splitlines()[2].split() == ["4", "9", "1", "2"]


def test_union_removes_duplicates(conn):
    out = show(conn, f"{D10} UNION {D20} ORDER BY JOB", save_as="15_union")
    assert n(out) == 4


def test_minus_is_order_sensitive(conn):
    a = show(conn, f"{D10} MINUS {D20} ORDER BY 1", save_as="15_minus_10_20")
    b = show(conn, f"{D20} MINUS {D10} ORDER BY 1", save_as="15_minus_20_10")
    assert (n(a), n(b)) == (2, 1)


def test_column_names_come_from_first_query(conn):
    out = show(conn, """SELECT ENAME AS NAME, SAL FROM EMP WHERE EMPNO = 1001
                        UNION ALL
                        SELECT DNAME, DEPTNO FROM DEPT WHERE DEPTNO = 40""", save_as="15_column_names")
    assert out.splitlines()[0].split() == ["NAME", "SAL"]


def test_column_count_mismatch_is_error(conn):
    err = error_of(conn, "SELECT ENAME, SAL FROM EMP UNION SELECT DNAME FROM DEPT")
    save("15_errors", err)
    assert err.startswith("ORA-01789")


def test_order_by_only_at_the_end(conn):
    err = error_of(conn, f"SELECT JOB FROM EMP WHERE DEPTNO = 10 ORDER BY JOB UNION {D20}")
    save("15_errors", err)
    assert err.startswith("ORA-03048")      # Oracle 23. 이전 버전은 ORA-00933


def test_union_all_with_order_by_alias_from_first_query(conn):
    out = show(conn, """SELECT ENAME AS NAME FROM EMP WHERE DEPTNO = 30
                        UNION ALL SELECT DNAME FROM DEPT WHERE DEPTNO = 30 ORDER BY NAME""")
    assert n(out) == 3


A = "SELECT 1 AS V FROM DUAL UNION ALL SELECT 1 FROM DUAL UNION ALL SELECT 2 FROM DUAL UNION ALL SELECT 3 FROM DUAL"
B = "SELECT 2 AS V FROM DUAL UNION ALL SELECT 3 FROM DUAL UNION ALL SELECT 3 FROM DUAL UNION ALL SELECT 4 FROM DUAL"


def test_practice_q1_set_counts(conn):
    counts = [n(show(conn, f"SELECT * FROM ({A}) {op} SELECT * FROM ({B})"))
              for op in ("UNION ALL", "UNION", "INTERSECT", "MINUS")]
    assert counts == [8, 4, 2, 1]
