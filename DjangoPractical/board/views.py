from django.db import transaction
from django.db.models import Count, F, IntegerField, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from core.exceptions import Conflict

from . import notify
from .filters import PostFilter
from .models import Comment, Post
from .pagination import FeedCursorPagination
from .permissions import IsAuthorOrReadOnly
from .serializers import CommentSerializer, PostSerializer, PostV2Serializer, PublishSerializer


def visible_posts(user):
    """발행 글은 모두에게, 임시 글은 작성자에게만 보인다(06편)."""
    qs = Post.objects.all()
    if user.is_authenticated:
        return qs.filter(Q(status=Post.Status.PUBLISHED) | Q(author=user))
    return qs.filter(status=Post.Status.PUBLISHED)


def comment_count_subquery():
    """글마다 댓글 수를 세는 상관 서브쿼리. JOIN + GROUP BY 집계와 달리
    페이지네이션의 COUNT 쿼리에서 빠지므로 COUNT가 단순해진다(13·14편)."""
    counts = (Comment.objects.filter(post=OuterRef("pk")).order_by().values("post")
              .annotate(c=Count("*")).values("c"))
    return Coalesce(Subquery(counts, output_field=IntegerField()), Value(0))


def with_list_relations(qs):
    """목록 N+1 방지(13편): 작성자는 JOIN, 태그는 별도 1쿼리, 댓글 수는 서브쿼리."""
    return (qs.select_related("author").prefetch_related("tags")
            .annotate(comment_count=comment_count_subquery()))


class PostViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    filterset_class = PostFilter
    search_fields = ["title", "content"]
    ordering_fields = ["created_at", "view_count", "title"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        return with_list_relations(visible_posts(self.request.user))

    def get_serializer_class(self):
        if self.action == "publish":
            return PublishSerializer
        return PostV2Serializer if self.request.version == "v2" else PostSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save(author=request.user)
        # 목록·상세와 같은 모양(comment_count 포함)으로 돌려주려고 다시 읽는다.
        post = self.get_queryset().get(pk=post.pk)
        data = self.get_serializer(post).data
        # 201에는 새 리소스 주소를 Location으로 알려 준다.
        return Response(data, status=201,
                        headers={"Location": f"/api/{request.version}/posts/{post.pk}/"})

    def retrieve(self, request, *args, **kwargs):
        post = self.get_object()
        # 조회수는 DB에서 더한다. 읽어서 더한 뒤 저장하면 동시 요청에서 값을 잃는다.
        Post.objects.filter(pk=post.pk).update(view_count=F("view_count") + 1)
        post.refresh_from_db(fields=["view_count"])
        return Response(self.get_serializer(post).data)

    @action(detail=True, methods=["post"])
    def publish(self, request, *args, **kwargs):
        post = self.get_object()
        if post.status == Post.Status.PUBLISHED:
            raise Conflict("이미 발행한 글이다.")
        PublishSerializer(data={}, context={"post": post}).is_valid(raise_exception=True)
        post.status = Post.Status.PUBLISHED
        post.published_at = timezone.now()
        post.save(update_fields=["status", "published_at", "updated_at"])
        post_id, title = post.id, post.title
        transaction.on_commit(lambda: notify.send_publish_webhook(post_id, title))
        post = self.get_queryset().get(pk=post_id)
        return Response(PostSerializer(post, context=self.get_serializer_context()).data)


class FeedView(generics.ListAPIView):
    """발행 글 최신순 피드. 커서 페이지네이션(04편)."""

    serializer_class = PostSerializer
    pagination_class = FeedCursorPagination
    filter_backends = []

    def get_queryset(self):
        return with_list_relations(Post.objects.filter(status=Post.Status.PUBLISHED))


class CommentListCreate(generics.ListCreateAPIView):
    """/posts/{post_id}/comments/ — 댓글은 글에 속한 하위 리소스(01편)."""

    serializer_class = CommentSerializer
    filter_backends = []

    def get_post(self):
        return get_object_or_404(visible_posts(self.request.user), pk=self.kwargs["post_id"])

    def get_queryset(self):
        return Comment.objects.filter(post=self.get_post()).select_related("author")

    def perform_create(self, serializer):
        serializer.save(post=self.get_post(), author=self.request.user)
