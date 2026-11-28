"""21편: TCL - COMMIT, ROLLBACK, SAVEPOINT, DDL의 자동 커밋, 다른 세션에서 보이는 시점."""
from sqld import connect, save, show


def cnt(c, where="1 = 1"):
    return int(show(c, f"SELECT COUNT(*) AS C FROM DEPT WHERE {where}").splitlines()[2])


def test_savepoint_partial_rollback(conn):
    cur = conn.cursor()
    cur.execute("INSERT INTO DEPT VALUES (50, '보안팀', '서울')")
    cur.execute("SAVEPOINT SP1")
    cur.execute("INSERT INTO DEPT VALUES (60, '재무팀', '광주')")
    cur.execute("SAVEPOINT SP2")
    cur.execute("INSERT INTO DEPT VALUES (70, '물류팀', '인천')")
    cur.execute("ROLLBACK TO SP1")                     # SP1 이후(60, 70)만 취소
    out = show(conn, "SELECT DEPTNO, DNAME FROM DEPT WHERE DEPTNO >= 50 ORDER BY DEPTNO", save_as="21_savepoint")
    assert out.endswith("(1개 행)")


def test_rollback_to_earlier_savepoint_removes_later_ones(conn):
    cur = conn.cursor()
    cur.execute("SAVEPOINT A")
    cur.execute("INSERT INTO DEPT VALUES (50, '보안팀', '서울')")
    cur.execute("SAVEPOINT B")
    cur.execute("ROLLBACK TO A")
    try:
        cur.execute("ROLLBACK TO B")
    except Exception as e:                               # B는 A로 돌아가며 사라졌다
        save("21_errors", str(e).splitlines()[0])
        assert str(e).startswith("ORA-01086")
    else:
        raise AssertionError


def test_uncommitted_change_is_invisible_to_other_session(conn):
    other = connect()
    try:
        conn.cursor().execute("INSERT INTO DEPT VALUES (50, '보안팀', '서울')")
        before = (cnt(conn, "DEPTNO = 50"), cnt(other, "DEPTNO = 50"))
        conn.commit()
        after = (cnt(conn, "DEPTNO = 50"), cnt(other, "DEPTNO = 50"))
        save("21_visibility", f"COMMIT 전: 내 세션 {before[0]}건, 다른 세션 {before[1]}건")
        save("21_visibility", f"COMMIT 후: 내 세션 {after[0]}건, 다른 세션 {after[1]}건")
        assert (before, after) == ((1, 0), (1, 1))
    finally:
        conn.cursor().execute("DELETE FROM DEPT WHERE DEPTNO = 50")
        conn.commit()
        other.close()


def test_ddl_commits_pending_dml(conn):
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO DEPT VALUES (50, '보안팀', '서울')")
        cur.execute("CREATE TABLE TMP_T (ID NUMBER)")      # DDL: 앞의 INSERT까지 커밋된다
        conn.rollback()
        remaining = cnt(conn, "DEPTNO = 50")
        save("21_visibility", f"INSERT → CREATE TABLE → ROLLBACK 후: {remaining}건")
        assert remaining == 1
    finally:
        cur.execute("DROP TABLE TMP_T PURGE")
        cur.execute("DELETE FROM DEPT WHERE DEPTNO = 50")
        conn.commit()


def test_failed_ddl_still_commits_before(conn):
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO DEPT VALUES (50, '보안팀', '서울')")
        try:
            cur.execute("CREATE TABLE DEPT (ID NUMBER)")    # 이미 있는 이름 → 실패
        except Exception as e:
            save("21_errors", str(e).splitlines()[0])
        conn.rollback()
        assert cnt(conn, "DEPTNO = 50") == 1               # DDL이 실패해도 앞 트랜잭션은 커밋됐다
    finally:
        cur.execute("DELETE FROM DEPT WHERE DEPTNO = 50")
        conn.commit()


def test_practice_q1_savepoint_sequence(conn):
    cur = conn.cursor()
    try:
        for sql in ["INSERT INTO DEPT VALUES (50, 'A', NULL)", "SAVEPOINT S1",
                    "INSERT INTO DEPT VALUES (51, 'B', NULL)", "SAVEPOINT S2",
                    "INSERT INTO DEPT VALUES (52, 'C', NULL)", "ROLLBACK TO S2",
                    "INSERT INTO DEPT VALUES (53, 'D', NULL)", "ROLLBACK TO S1", "COMMIT"]:
            cur.execute(sql)
        out = show(conn, "SELECT DEPTNO FROM DEPT WHERE DEPTNO >= 50 ORDER BY DEPTNO")
        assert [l.strip() for l in out.splitlines()[2:-1]] == ["50"]
    finally:
        cur.execute("DELETE FROM DEPT WHERE DEPTNO >= 50")
        conn.commit()
