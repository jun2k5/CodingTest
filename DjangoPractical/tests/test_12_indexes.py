"""12편: B-tree·복합·부분 인덱스. PostgreSQL은 DDL도 트랜잭션 안에서 롤백되므로
인덱스를 지운 상태의 계획을 본 뒤 테스트 롤백으로 되살린다."""
import pytest
from django.core.management import call_command
from django.db import connection

from tests.conftest import save
from tests.perfdata import explain, perf_data, run_sql  # noqa: F401

pytestmark = pytest.mark.django_db

BY_AUTHOR = ("SELECT id FROM board_post WHERE author_id = 100042 "
             "ORDER BY created_at DESC LIMIT 20")
PUBLISHED_FEED = ("SELECT id FROM board_post WHERE status = 'published' "
                  "ORDER BY created_at DESC, id DESC LIMIT 20")


def fk_index_name():
    with connection.cursor() as cur:
        cur.execute("SELECT indexname FROM pg_indexes WHERE tablename = 'board_post' "
                    "AND indexdef LIKE '%(author_id)'")
        return cur.fetchone()[0]


def test_indexes_on_table(perf_data):
    with connection.cursor() as cur:
        cur.execute("SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'board_post' "
                    "ORDER BY indexname")
        rows = cur.fetchall()
    text = "\n".join(f"{n}\n  {d.split(' USING ')[1]}" for n, d in rows)
    save("12_indexes.txt", text)
    assert "post_published_created_idx" in text


def test_composite_index_removes_sort(perf_data):
    with_idx = explain(BY_AUTHOR)
    run_sql("DROP INDEX post_author_created_idx")
    without = explain(BY_AUTHOR)
    save("12_composite.txt", f"[복합 인덱스 없음: FK 인덱스만]\n{without}\n\n[복합 인덱스 (author_id, created_at DESC)]\n{with_idx}")
    assert "Sort" in without and "Sort" not in with_idx


def test_partial_index_for_published_feed(perf_data):
    with_idx = explain(PUBLISHED_FEED)
    run_sql("DROP INDEX post_published_created_idx")
    without = explain(PUBLISHED_FEED)
    save("12_partial.txt", f"[부분 인덱스 없음]\n{without}\n\n[부분 인덱스 WHERE status = 'published']\n{with_idx}")
    assert "post_published_created_idx" in with_idx and "Seq Scan" in without


def test_leading_column_rule(perf_data):
    """복합 인덱스 (author_id, created_at)은 created_at만으로 찾는 조건에는 쓰기 어렵다."""
    run_sql("DROP INDEX post_published_created_idx")
    plan = explain("SELECT count(*) FROM board_post WHERE created_at >= timestamptz '2026-11-01 00:00+09'")
    save("12_leading.txt", plan)
    assert "Seq Scan" in plan


def test_index_sizes(perf_data):
    with connection.cursor() as cur:
        cur.execute("SELECT 'post_published_created_idx', pg_relation_size('post_published_created_idx') "
                    "UNION ALL SELECT 'post_author_created_idx', pg_relation_size('post_author_created_idx')")
        rows = cur.fetchall()
    sizes = dict(rows)
    save("12_sizes.txt", "# 실행마다 다름\n" + "\n".join(f"{k}: {v // 1024} kB" for k, v in rows))
    assert sizes["post_published_created_idx"] > 0


def test_sqlmigrate_shows_index_sql(capsys):
    call_command("sqlmigrate", "board", "0001")
    sql = capsys.readouterr().out
    lines = [l for l in sql.splitlines() if "CREATE INDEX" in l and "_idx\"" in l]
    save("12_sqlmigrate.txt", "\n".join(lines))
    assert any("WHERE" in l for l in lines)
