from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CommentListCreate, FeedView, PostViewSet

router = DefaultRouter()
router.register("posts", PostViewSet, basename="post")

urlpatterns = [
    path("feed/", FeedView.as_view(), name="feed"),
    path("posts/<int:post_id>/comments/", CommentListCreate.as_view(), name="post-comments"),
    *router.urls,
]
