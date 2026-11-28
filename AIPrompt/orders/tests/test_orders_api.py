import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from orders.models import Order, OrderItem, Product

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user("alice", password="local-test-pw")


@pytest.fixture
def api(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def make_order(owner, n_items=2):
    order = Order.objects.create(owner=owner)
    for i in range(n_items):
        product = Product.objects.create(name=f"상품{i}", price=1000 * (i + 1), stock=10)
        OrderItem.objects.create(order=order, product=product, quantity=2, unit_price=product.price)
    return order


def test_list_requires_login():
    assert APIClient().get("/api/orders/").status_code == 403


def test_list_shows_only_my_orders(api, user):
    make_order(user)
    make_order(get_user_model().objects.create_user("bob"))
    res = api.get("/api/orders/")
    assert res.status_code == 200 and res.json()["count"] == 1


def test_total_uses_quantity(api, user):
    order = make_order(user, n_items=2)          # 1000×2 + 2000×2
    res = api.get(f"/api/orders/{order.id}/")
    assert res.json()["total"] == 6000


def test_list_query_count_does_not_grow_with_orders(api, user, django_assert_max_num_queries):
    for _ in range(5):
        make_order(user, n_items=3)
    with django_assert_max_num_queries(5):     # 세션·카운트·주문·항목+상품 프리페치
        assert api.get("/api/orders/").status_code == 200
