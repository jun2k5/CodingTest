"""S3 호환 저장소 접근(15~16편). 로컬은 SeaweedFS, 운영은 AWS S3를 같은 코드로 쓴다."""
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings


def _client(endpoint: str):
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"},
                      retries={"max_attempts": 2}, connect_timeout=2, read_timeout=5),
    )


@lru_cache(maxsize=1)
def internal_client():
    """서버가 저장소와 직접 통신할 때(HEAD, GET 일부)."""
    return _client(settings.S3_ENDPOINT_URL)


@lru_cache(maxsize=1)
def public_client():
    """브라우저에 줄 presigned URL을 만들 때. 서명에 호스트가 들어가므로 브라우저가 쓰는 주소로 만든다."""
    return _client(settings.S3_PUBLIC_ENDPOINT_URL)


def presign_put(key: str, content_type: str) -> str:
    # Content-Type을 서명에 넣는다. 업로드할 때 다른 Content-Type을 보내면 서명이 맞지 않아 거부된다.
    return public_client().generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.S3_BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=settings.UPLOAD_URL_EXPIRES,
    )


def presign_get(key: str, filename: str) -> str:
    return public_client().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_BUCKET, "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"'},
        ExpiresIn=settings.UPLOAD_URL_EXPIRES,
    )


def head(key: str) -> dict | None:
    try:
        return internal_client().head_object(Bucket=settings.S3_BUCKET, Key=key)
    except ClientError as exc:
        if exc.response["Error"]["Code"] in {"404", "NoSuchKey", "NotFound"}:
            return None
        raise


def read_head_bytes(key: str, n: int = 16) -> bytes:
    """파일 앞부분만 읽는다(매직 바이트 검사, 16편)."""
    obj = internal_client().get_object(Bucket=settings.S3_BUCKET, Key=key, Range=f"bytes=0-{n - 1}")
    return obj["Body"].read()


def delete(key: str) -> None:
    internal_client().delete_object(Bucket=settings.S3_BUCKET, Key=key)


def storage_ready() -> bool:
    try:
        internal_client().head_bucket(Bucket=settings.S3_BUCKET)
        return True
    except (BotoCoreError, ClientError):
        return False


def ensure_bucket(cors_origins: list[str]) -> None:
    """버킷과 CORS 규칙을 만든다(16편). 브라우저가 직접 PUT하려면 CORS가 필요하다."""
    s3 = internal_client()
    try:
        s3.head_bucket(Bucket=settings.S3_BUCKET)
    except ClientError:
        s3.create_bucket(Bucket=settings.S3_BUCKET)
    s3.put_bucket_cors(Bucket=settings.S3_BUCKET, CORSConfiguration={"CORSRules": [{
        "AllowedOrigins": cors_origins,
        "AllowedMethods": ["PUT", "GET"],
        "AllowedHeaders": ["Content-Type"],
        "ExposeHeaders": ["ETag"],
        "MaxAgeSeconds": 600,
    }]})
