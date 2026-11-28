"""20편: DML(INSERT·UPDATE·DELETE)과 MERGE. 테스트마다 ROLLBACK된다(conn 픽스처)."""
import pytest

from sqld import error_of, execute, save, show


def one(conn, sql):
    return show(conn, sql).splitlines()[2].split()


def test_insert_with_and_without_column_list(conn):
    execute(conn, "INSERT INTO DEPT (DEPTNO, DNAME) VALUES (50, '보안팀')", save_as="20_rows",
            label="컬럼 지정 INSERT")
    execute(conn, "INSERT INTO DEPT VALUES (60, '재무팀', '광주')", save_as="20_rows", label="전체 컬럼 INSERT")
    out = show(conn, "SELECT DEPTNO, DNAME, LOC FROM DEPT WHERE DEPTNO >= 50 ORDER BY DEPTNO", save_as="20_insert")
    assert out.splitlines()[2].split() == ["50", "보안팀", "(null)"]


def test_insert_errors(conn):
    e1 = error_of(conn, "INSERT INTO DEPT VALUES (70, '물류팀')")                       # 값 개수 부족
    e2 = error_of(conn, "INSERT INTO DEPT (DEPTNO) VALUES (70)")                        # DNAME NOT NULL
    e3 = error_of(conn, "INSERT INTO DEPT VALUES (10, '중복팀', '서울')")                # PK 중복
    for e in (e1, e2, e3):
        save("20_errors", e)
    assert (e1[:9], e2[:9], e3[:9]) == ("ORA-00947", "ORA-01400", "ORA-00001")


def test_insert_select_copies_rows(conn):
    n = execute(conn, """INSERT INTO ORDERS (ORDER_NO, ORDER_DATE)
                         SELECT EMPNO, HIREDATE FROM EMP WHERE DEPTNO = 30""", save_as="20_rows",
                label="INSERT ... SELECT")
    assert n == 2


def test_update_with_subquery(conn):
    n = execute(conn, """UPDATE EMP SET SAL = SAL * 1.1
                         WHERE DEPTNO = (SELECT DEPTNO FROM DEPT WHERE DNAME = '인사팀')""",
                save_as="20_rows", label="UPDATE(인사팀 10% 인상)")
    assert n == 2 and one(conn, "SELECT SAL FROM EMP WHERE EMPNO = 1011") == ["3520"]


def test_update_without_where_changes_every_row(conn):
    assert execute(conn, "UPDATE EMP SET COMM = 0", save_as="20_rows", label="WHERE 없는 UPDATE") == 12


def test_delete_can_be_rolled_back(conn):
    n = execute(conn, "DELETE FROM EMP WHERE DEPTNO = 20", save_as="20_rows", label="DELETE")
    assert n == 4 and one(conn, "SELECT COUNT(*) FROM EMP") == ["8"]
    conn.rollback()
    assert one(conn, "SELECT COUNT(*) FROM EMP") == ["12"]


def test_delete_parent_with_children_is_error(conn):
    e = error_of(conn, "DELETE FROM DEPT WHERE DEPTNO = 30")
    save("20_errors", e)
    assert e.startswith("ORA-02292")


@pytest.fixture
def bonus(db):
    cur = db.cursor()
    cur.execute("CREATE TABLE BONUS (EMPNO NUMBER(4) PRIMARY KEY, AMOUNT NUMBER(7))")
    cur.execute("INSERT INTO BONUS VALUES (1008, 100)")
    cur.execute("INSERT INTO BONUS VALUES (1009, 100)")
    cur.execute("INSERT INTO BONUS VALUES (1001, 100)")      # 20번 부서가 아닌 사원
    db.commit()
    yield
    cur.execute("DROP TABLE BONUS PURGE")


def test_merge_updates_matched_and_inserts_new(conn, bonus):
    n = execute(conn, """
        MERGE INTO BONUS B
        USING (SELECT EMPNO, SAL FROM EMP WHERE DEPTNO = 20) E
        ON (B.EMPNO = E.EMPNO)
        WHEN MATCHED THEN UPDATE SET B.AMOUNT = E.SAL * 0.1
        WHEN NOT MATCHED THEN INSERT (EMPNO, AMOUNT) VALUES (E.EMPNO, E.SAL * 0.05)""",
                save_as="20_rows", label="MERGE")
    out = show(conn, "SELECT EMPNO, AMOUNT FROM BONUS ORDER BY EMPNO", save_as="20_merge")
    assert n == 4
    assert [l.split() for l in out.splitlines()[2:-1]] == [
        ["1001", "100"], ["1003", "275"], ["1008", "300"], ["1009", "300"], ["1010", "140"]]


def test_merge_on_column_cannot_be_updated(conn, bonus):
    e = error_of(conn, """MERGE INTO BONUS B USING (SELECT EMPNO FROM EMP WHERE DEPTNO = 20) E
                          ON (B.EMPNO = E.EMPNO) WHEN MATCHED THEN UPDATE SET B.EMPNO = E.EMPNO""")
    save("20_errors", e)
    assert e.startswith("ORA-38104")
