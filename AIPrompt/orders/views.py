from rest_framework import viewsets

from .models import Order
from .serializers import OrderSerializer


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    """로그인한 사용자 자신의 주문만 보여 준다."""

    serializer_class = OrderSerializer

    def get_queryset(self):
        return (Order.objects.filter(owner=self.request.user)
                .prefetch_related("items__product").order_by("-created_at"))
