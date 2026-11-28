import pytest

pytestmark = pytest.mark.django_db


def test_healthz(client):
    assert client.get("/healthz").json()["status"] == "ok"


@pytest.mark.s3
def test_readyz_checks_db_and_storage(client):
    body = client.get("/readyz").json()
    assert body == {"status": "ok", "checks": {"db": "ok", "storage": "ok"}}
