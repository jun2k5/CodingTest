from rest_framework.pagination import CursorPagination, PageNumberPagination


class PostPagination(PageNumberPagination):
    """오프셋 방식(04편). page_size는 최대 100까지 클라이언트가 고른다."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class FeedCursorPagination(CursorPagination):
    """커서 방식(04편). 정렬 키가 유일해야 하므로 id를 함께 쓴다."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
    ordering = ("-created_at", "-id")
