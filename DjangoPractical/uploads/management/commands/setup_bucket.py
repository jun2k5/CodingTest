from django.conf import settings
from django.core.management.base import BaseCommand

from uploads.storage import ensure_bucket


class Command(BaseCommand):
    help = "첨부파일 버킷과 CORS 규칙을 만든다"

    def handle(self, *args, **options):
        ensure_bucket(settings.UPLOAD_CORS_ORIGINS)
        self.stdout.write(f"bucket={settings.S3_BUCKET} cors={settings.UPLOAD_CORS_ORIGINS}")
