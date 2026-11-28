"""22편: DDL, 제약 조건, DCL."""
import oracledb
import pytest

from sqld import connect_as, error_of, save, show

SYS_PW = "local-sys-pw"     # docker-compose.yml의 로컬 전용 테스트 값


def lines(out):
    return [l.split() for l in out.splitlines()[2:-1]]


@pytest.fixture
def ddl(db):
    """테스트용 테이블을 만들고 끝나면 지운다(DDL은 자동 커밋)."""
    cur = db.cursor()
    made = []

    def run(sql):
        cur.execute(sql)
        if sql.strip().upper().startswith("CREATE TABLE"):
            made.append(sql.split()[2])
    yield run
    for t in reversed(made):
        try:
            cur.execute(f"DROP TABLE {t} CASCADE CONSTRAINTS PURGE")
        except oracledb.DatabaseError:
            pass
    db.commit()


def test_constraints(conn, ddl):
    ddl("""CREATE TABLE T_PARENT (ID NUMBER(3) CONSTRAINT PK_T_PARENT PRIMARY KEY,
                                  CODE VARCHAR2(5) CONSTRAINT UK_T_CODE UNIQUE,
                                  QTY NUMBER(3) CONSTRAINT CK_T_QTY CHECK (QTY >= 0))""")
    cur = conn.cursor()
    cur.execute("INSERT INTO T_PARENT VALUES (1, NULL, 1)")
    cur.execute("INSERT INTO T_PARENT VALUES (2, NULL, 1)")          # UNIQUE 컬럼에 NULL 여러 개 허용
    cur.execute("INSERT INTO T_PARENT VALUES (4, 'B', NULL)")        # CHECK(QTY >= 0)는 NULL을 통과시킨다
    errs = [error_of(conn, "INSERT INTO T_PARENT VALUES (NULL, 'A', 1)"),   # PK에 NULL
            error_of(conn, "INSERT INTO T_PARENT VALUES (3, 'A', -1)")]     # CHECK
    for e in errs:
        save("22_errors", e)
    assert [e[:9] for e in errs] == ["ORA-01400", "ORA-02290"]


def test_foreign_key_on_delete_options(conn, ddl):
    ddl("CREATE TABLE T_P (ID NUMBER PRIMARY KEY)")
    ddl("CREATE TABLE T_C_CASCADE (ID NUMBER, PID NUMBER REFERENCES T_P (ID) ON DELETE CASCADE)")
    ddl("CREATE TABLE T_C_SETNULL (ID NUMBER, PID NUMBER REFERENCES T_P (ID) ON DELETE SET NULL)")
    cur = conn.cursor()
    cur.execute("INSERT INTO T_P VALUES (1)")
    cur.execute("INSERT INTO T_C_CASCADE VALUES (10, 1)")
    cur.execute("INSERT INTO T_C_SETNULL VALUES (20, 1)")
    cur.execute("DELETE FROM T_P WHERE ID = 1")
    out = show(conn, """SELECT (SELECT COUNT(*) FROM T_C_CASCADE) AS CASCADE_ROWS,
                               (SELECT COUNT(*) FROM T_C_SETNULL WHERE PID IS NULL) AS SETNULL_ROWS FROM DUAL""",
               save_as="22_on_delete")
    assert lines(out)[0] == ["0", "1"]


def test_alter_table(conn, ddl):
    ddl("CREATE TABLE T_ALT (ID NUMBER, NAME VARCHAR2(5))")
    ddl("ALTER TABLE T_ALT ADD (EMAIL VARCHAR2(50))")
    ddl("ALTER TABLE T_ALT MODIFY (NAME VARCHAR2(20) NOT NULL)")
    ddl("ALTER TABLE T_ALT RENAME COLUMN EMAIL TO MAIL")
    ddl("ALTER TABLE T_ALT DROP COLUMN MAIL")
    ddl("ALTER TABLE T_ALT ADD CONSTRAINT PK_T_ALT PRIMARY KEY (ID)")
    out = show(conn, """SELECT COLUMN_NAME, DATA_TYPE, DATA_LENGTH, NULLABLE FROM USER_TAB_COLUMNS
                        WHERE TABLE_NAME = 'T_ALT' ORDER BY COLUMN_ID""", save_as="22_alter")
    assert lines(out) == [["ID", "NUMBER", "22", "N"], ["NAME", "VARCHAR2", "20", "N"]]


def test_truncate_cannot_be_rolled_back_but_delete_can(conn, ddl):
    ddl("CREATE TABLE T_DEL AS SELECT * FROM EMP")
    ddl("CREATE TABLE T_TRUNC AS SELECT * FROM EMP")
    cur = conn.cursor()
    cur.execute("DELETE FROM T_DEL")
    conn.rollback()
    cur.execute("TRUNCATE TABLE T_TRUNC")
    conn.rollback()
    out = show(conn, """SELECT (SELECT COUNT(*) FROM T_DEL) AS AFTER_DELETE_ROLLBACK,
                               (SELECT COUNT(*) FROM T_TRUNC) AS AFTER_TRUNCATE_ROLLBACK FROM DUAL""",
               save_as="22_truncate")
    assert lines(out)[0] == ["12", "0"]


def test_ctas_copies_only_not_null_constraints(conn, ddl):
    ddl("CREATE TABLE T_COPY AS SELECT * FROM EMP")
    out = show(conn, """SELECT
        (SELECT COUNT(*) FROM USER_CONSTRAINTS WHERE TABLE_NAME = 'EMP')    AS EMP_CONS,
        (SELECT COUNT(*) FROM USER_CONSTRAINTS WHERE TABLE_NAME = 'T_COPY') AS COPY_CONS,
        (SELECT COUNT(*) FROM USER_CONSTRAINTS WHERE TABLE_NAME = 'T_COPY' AND CONSTRAINT_TYPE = 'C') AS COPY_CHECK
        FROM DUAL""", save_as="22_ctas")
    assert lines(out)[0] == ["4", "1", "1"]       # EMP: PK·FK 2개·NOT NULL / 복사본: NOT NULL만


@pytest.fixture
def reader():
    """SYSTEM으로 임시 사용자를 만들고 끝나면 지운다(로컬 전용)."""
    sysconn = connect_as("system", SYS_PW)
    cur = sysconn.cursor()
    cur.execute("CREATE USER SQLD_READER IDENTIFIED BY reader_local_pw")
    cur.execute("GRANT CREATE SESSION TO SQLD_READER")
    yield sysconn
    cur.execute("DROP USER SQLD_READER CASCADE")
    sysconn.close()


def test_grant_and_revoke_object_privilege(conn, reader):
    owner = conn.cursor()
    rc = connect_as("SQLD_READER", "reader_local_pw")
    try:
        before = error_of(rc, "SELECT COUNT(*) FROM SQLD.EMP")
        owner.execute("GRANT SELECT ON EMP TO SQLD_READER")
        granted = show(rc, "SELECT COUNT(*) AS CNT FROM SQLD.EMP").splitlines()[2].strip()
        no_delete = error_of(rc, "DELETE FROM SQLD.EMP")
        owner.execute("REVOKE SELECT ON EMP FROM SQLD_READER")
        after = error_of(rc, "SELECT COUNT(*) FROM SQLD.EMP")
        for e in (before, no_delete, after):
            save("22_errors", e)
        assert (before[:9], granted, no_delete[:9], after[:9]) == ("ORA-00942", "12", "ORA-41900", "ORA-00942")   # 23 이전은 ORA-01031
    finally:
        rc.close()
