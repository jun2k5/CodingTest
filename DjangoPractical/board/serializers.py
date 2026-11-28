from django.db import transaction
from rest_framework import serializers

from .models import Comment, Post, Tag

MAX_TAGS = 5


class TagNamesField(serializers.ListField):
    """태그는 이름 목록으로 받고 이름 목록으로 돌려준다(03편)."""

    child = serializers.RegexField(
        r"^[0-9A-Za-z가-힣_-]{1,30}$",
        error_messages={"invalid": "태그는 한글·영문·숫자·_·- 1~30자다."},
    )

    def to_representation(self, value):
        return [t.name for t in value.all()]


class PostSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)
    tags = TagNamesField(required=False, max_length=MAX_TAGS)
    comment_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = ["id", "title", "content", "status", "tags", "author", "view_count",
                  "comment_count", "created_at", "updated_at", "published_at"]
        read_only_fields = ["status", "view_count", "created_at", "updated_at", "published_at"]

    def validate_title(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("제목은 공백을 빼고 2자 이상이다.")
        return value

    def validate_tags(self, value):
        names = [v.lower() for v in value]
        if len(set(names)) != len(names):
            raise serializers.ValidationError("같은 태그를 두 번 넣을 수 없다.")
        return names

    @transaction.atomic
    def create(self, validated_data):
        names = validated_data.pop("tags", [])
        post = Post.objects.create(**validated_data)
        _set_tags(post, names)
        return post

    @transaction.atomic
    def update(self, instance, validated_data):
        names = validated_data.pop("tags", None)
        instance = super().update(instance, validated_data)
        if names is not None:
            _set_tags(instance, names)
        return instance


class PostV2Serializer(PostSerializer):
    """v2는 작성자를 객체로 돌려준다(06편 버전 관리 예)."""

    author = serializers.SerializerMethodField()

    def get_author(self, obj) -> dict:
        return {"id": obj.author_id, "username": obj.author.username}


class PublishSerializer(serializers.Serializer):
    """발행 전 검사: 본문 10자 이상(03편 객체 수준 검증)."""

    def validate(self, attrs):
        post = self.context["post"]
        if len(post.content.strip()) < 10:
            raise serializers.ValidationError({"content": "발행하려면 본문이 10자 이상이어야 한다."})
        return attrs


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "content", "author", "created_at"]


def _set_tags(post, names):
    Tag.objects.bulk_create([Tag(name=n) for n in names], ignore_conflicts=True)
    post.tags.set(Tag.objects.filter(name__in=names))
