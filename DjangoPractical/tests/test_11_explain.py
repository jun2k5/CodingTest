"""11편: EXPLAIN ANALYZE 읽기."""
import pytest

from tests.conftest import save
from tests.perfdata import explain, explain_full, perf_data  # noqa: F401

pytestmark = pytest.mark.django_db


def test_seq_scan_with_filter(perf_data):
    plan = explain("SELECT id FROM board_post WHERE view_count = 1234")
    save("11_seq_scan.txt", plan)
    assert "Seq Scan on board_post" in plan and "Rows Removed by Filter" in plan


def test_index_scan_by_pk(perf_data):
    plan = explain("SELECT id, title FROM board_post WHERE id = 150000")
    save("11_index_scan.txt", plan)
    assert "Index Scan using board_post_pkey" in plan


def test_limit_stops_early(perf_data):
    """LIMIT이 있으면 인덱스 순서대로 읽다가 20개에서 멈춘다."""
    plan = explain("SELECT id FROM board_post WHERE status = 'published' "
                   "ORDER BY created_at DESC, id DESC LIMIT 20")
    save("11_limit.txt", plan)
    assert "Limit (actual rows=20" in plan


def test_sort_node(perf_data):
    plan = explain("SELECT id FROM board_post ORDER BY view_count DESC LIMIT 10")
    save("11_sort.txt", plan)
    assert "Sort Key: view_count DESC" in plan and "top-N heapsort" in plan


def test_estimate_vs_actual(perf_data):
    """COSTS를 켜면 예상 행 수(rows=)와 실제 행 수(actual rows=)를 나란히 볼 수 있다."""
    plan = explain_full("SELECT id FROM board_post WHERE view_count < 100")
    save("11_full.txt", "# 실행마다 다름\n" + plan)
    assert "actual time=" in plan
