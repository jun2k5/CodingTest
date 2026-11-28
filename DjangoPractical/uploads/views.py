"""Presigned URL 업로드 흐름(15~16편).

1. POST /posts/{id}/attachments/  → 업로드 URL 발급(첨부 행은 pending)
2. 클라이언트가 저장소에 직접 PUT
3. POST /attachments/{id}/complete/ → 서버가 저장소의 실제 파일을 확인하고 uploaded로 바꾼다
4. GET /attachments/{id}/download/ → 내려받기 URL 발급
"""
import uuid

from django.conf import settings
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from board.models import Post
from board.views import visible_posts
from core.exceptions import Conflict

from . import storage
from .models import Attachment
from .validators import check_declared, check_magic


class UploadRequestSerializer(serializers.Serializer):
    filename = serializers.CharField(max_length=200)
    content_type = serializers.CharField(max_length=100)
    size = serializers.IntegerField()

    def validate(self, attrs):
        errors = check_declared(attrs["filename"], attrs["content_type"], attrs["size"],
                                settings.UPLOAD_MAX_BYTES)
        if errors:
            raise serializers.ValidationError({"file": errors})
        return attrs


def _out(att: Attachment) -> dict:
    return {"id": str(att.id), "filename": att.filename, "content_type": att.content_type,
            "size": att.size, "status": att.status}


class AttachmentCreate(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=UploadRequestSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request, post_id, **kwargs):
        post = get_object_or_404(Post, pk=post_id, author=request.user)
        s = UploadRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        # 저장소 키는 서버가 정한다. 클라이언트 파일 이름을 키에 쓰면 덮어쓰기·경로 문제가 생긴다.
        ext = data["filename"].lower().rsplit(".", 1)[-1]
        key = f"posts/{post.id}/{uuid.uuid4().hex}.{ext}"
        att = Attachment.objects.create(post=post, owner=request.user, filename=data["filename"],
                                        content_type=data["content_type"], size=data["size"], key=key)
        return Response({
            **_out(att),
            "upload": {"method": "PUT", "url": storage.presign_put(key, att.content_type),
                       "headers": {"Content-Type": att.content_type},
                       "expires_in": settings.UPLOAD_URL_EXPIRES},
        }, status=status.HTTP_201_CREATED)


class AttachmentComplete(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, attachment_id, **kwargs):
        att = get_object_or_404(Attachment, pk=attachment_id, owner=request.user)
        if att.status == Attachment.Status.UPLOADED:
            raise Conflict("이미 완료한 업로드다.")
        meta = storage.head(att.key)
        if meta is None:
            raise Conflict("저장소에 파일이 없다. 업로드를 먼저 끝내야 한다.")
        problems = []
        if meta["ContentLength"] != att.size:
            problems.append(f"신고한 크기({att.size})와 실제 크기({meta['ContentLength']})가 다르다")
        if meta["ContentLength"] > settings.UPLOAD_MAX_BYTES:
            problems.append("최대 크기를 넘었다")
        if not check_magic(att.content_type, storage.read_head_bytes(att.key)):
            problems.append("파일 내용이 Content-Type과 맞지 않는다")
        if problems:
            storage.delete(att.key)
            att.delete()
            raise serializers.ValidationError({"file": problems})
        att.status = Attachment.Status.UPLOADED
        att.save(update_fields=["status"])
        return Response(_out(att))


class AttachmentDownload(APIView):
    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request, attachment_id, **kwargs):
        att = get_object_or_404(Attachment, pk=attachment_id, status=Attachment.Status.UPLOADED,
                                post__in=visible_posts(request.user))
        return Response({"url": storage.presign_get(att.key, att.filename),
                         "expires_in": settings.UPLOAD_URL_EXPIRES})
