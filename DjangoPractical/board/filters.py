import django_filters

from .models import Post


class PostFilter(django_filters.FilterSet):
    """05편: 허용한 필드만 거른다."""

    author = django_filters.CharFilter(field_name="author__username")
    tag = django_filters.CharFilter(field_name="tags__name", lookup_expr="iexact")
    created_after = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_before = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lt")

    class Meta:
        model = Post
        fields = ["status", "author", "tag", "created_after", "created_before"]
