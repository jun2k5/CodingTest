"""07편: pytest-django 기본과 픽스처."""
import pytest
from django.db import connection

from board.models import Post


def test_db_access_needs_marker():
    """django_db 표시가 없으면 DB를 쓸 수 없다."""
    with pytest.raises(RuntimeError, match="Database access not allowed"):
        Post.objects.count()


@pytest.mark.django_db
def test_each_test_is_rolled_back_1(user):
    Post.objects.create(author=user, title="롤백될 글")
    assert Post.objects.count() == 1


@pytest.mark.django_db
def test_each_test_is_rolled_back_2():
    """앞 테스트가 만든 글은 트랜잭션 롤백으로 사라졌다."""
    assert Post.objects.count() == 0


@pytest.mark.django_db
def test_test_database_name():
    assert connection.settings_dict["NAME"] == "test_dprac"


@pytest.mark.django_db
def test_settings_fixture_is_restored(settings):
    settings.UPLOAD_MAX_BYTES = 10
    from django.conf import settings as real

    assert real.UPLOAD_MAX_BYTES == 10


def test_settings_back_to_default():
    from django.conf import settings

    assert settings.UPLOAD_MAX_BYTES == 10 * 1024 * 1024


@pytest.mark.parametrize(("title", "ok"), [("두 글자", True), ("a", False), ("  a  ", False)])
@pytest.mark.django_db
def test_parametrize_title(auth, title, ok):
    res = auth.post("/api/v1/posts/", {"title": title}, format="json")
    assert (res.status_code == 201) is ok


@pytest.mark.django_db(transaction=True)
def test_on_commit_runs_only_after_commit(user, django_capture_on_commit_callbacks):
    """transaction=True는 실제로 커밋한다. on_commit 콜백 확인은 보통 아래 픽스처로 한다."""
    from django.db import transaction

    called = []
    with django_capture_on_commit_callbacks(execute=True):
        with transaction.atomic():
            transaction.on_commit(lambda: called.append("sent"))
    assert called == ["sent"]
