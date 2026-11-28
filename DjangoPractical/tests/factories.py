"""테스트 데이터 팩토리(08편)."""
import factory
from django.contrib.auth import get_user_model

from board.models import Comment, Post, Tag


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()
        django_get_or_create = ("username",)
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"user{n}")
    password = factory.django.Password("local-test-pw")


class TagFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Tag
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"tag{n}")


class PostFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Post
        skip_postgeneration_save = True

    author = factory.SubFactory(UserFactory)
    title = factory.Sequence(lambda n: f"글 {n}")
    content = "팩토리가 만든 본문입니다."

    class Params:
        # PostFactory(published=True)로 발행 글을 만든다.
        published = factory.Trait(status=Post.Status.PUBLISHED)

    @factory.post_generation
    def tags(self, create, extracted, **kwargs):
        if create and extracted:
            self.tags.add(*[TagFactory(name=n) if isinstance(n, str) else n for n in extracted])


class CommentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Comment

    post = factory.SubFactory(PostFactory, published=True)
    author = factory.SubFactory(UserFactory)
    content = factory.Sequence(lambda n: f"댓글 {n}")
