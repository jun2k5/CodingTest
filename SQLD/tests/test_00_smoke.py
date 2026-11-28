from sqld import show


def test_sample_data_loaded(conn):
    out = show(conn, "SELECT DEPTNO, DNAME, LOC FROM DEPT ORDER BY DEPTNO", save_as="00_dept")
    assert "기획팀" in out and out.endswith("(4개 행)")


def test_emp_count(conn):
    assert show(conn, "SELECT COUNT(*) AS CNT FROM EMP").splitlines()[2].strip() == "12"
