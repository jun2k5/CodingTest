import pytest

from sqld import ROOT, connect, run_script


@pytest.fixture(scope="session", autouse=True)
def _clean_error_outputs():
    from sqld import OUTPUTS
    for f in list(OUTPUTS.glob("*_errors.txt")) + list(OUTPUTS.glob("*_rows.txt")) + list(OUTPUTS.glob("*_visibility.txt")):
        f.unlink()


@pytest.fixture(scope="session")
def db():
    conn = connect()
    with conn.cursor() as cur:
        for t in ("ORDER_ITEM", "ORDERS", "EMP", "SALGRADE", "DEPT"):
            try:
                cur.execute(f"DROP TABLE {t} CASCADE CONSTRAINTS PURGE")
            except Exception:
                pass
    run_script(conn, ROOT / "schema.sql")
    yield conn
    conn.close()


@pytest.fixture
def conn(db):
    """테스트마다 변경을 되돌린다(DML 편). DDL은 자동 커밋되므로 테스트가 직접 정리한다."""
    yield db
    db.rollback()
