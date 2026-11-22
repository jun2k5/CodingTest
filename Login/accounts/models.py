"""07편: API 키. 원문은 발급할 때 한 번만 보여 주고, DB에는 해시만 남긴다."""
import hashlib
from datetime import timedelta
import hmac
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

PREFIX = "lk_"


def hash_key(raw: str) -> str:
    # API 키는 충분히 긴 난수라 무차별 대입이 불가능하다. 그래서 비밀번호와 달리 빠른 해시로 충분하다.
    return hashlib.sha256(raw.encode()).hexdigest()


class ApiKey(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=50)
    lookup = models.CharField(max_length=16, unique=True)      # 키 앞부분: 조회용, 화면 표시용
    key_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True)
    revoked_at = models.DateTimeField(null=True)

    @classmethod
    def issue(cls, user, name: str) -> tuple["ApiKey", str]:
        lookup = secrets.token_hex(4)
        raw = f"{PREFIX}{lookup}_{secrets.token_urlsafe(32)}"
        return cls.objects.create(user=user, name=name, lookup=lookup, key_hash=hash_key(raw)), raw

    @classmethod
    def verify(cls, raw: str) -> "ApiKey | None":
        try:
            prefix, lookup, _secret = raw.split("_", 2)
        except ValueError:
            return None
        if f"{prefix}_" != PREFIX:
            return None
        key = cls.objects.filter(lookup=lookup, revoked_at__isnull=True).select_related("user").first()
        if key is None or not hmac.compare_digest(key.key_hash, hash_key(raw)):
            return None
        key.last_used_at = timezone.now()
        key.save(update_fields=["last_used_at"])
        return key


class SocialAccount(models.Model):
    """09편: 외부 로그인 계정 연결. 이메일이 아니라 (발급자, sub) 쌍으로 식별한다."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    issuer = models.CharField(max_length=200)
    subject = models.CharField(max_length=255)
    email = models.EmailField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["issuer", "subject"], name="uniq_issuer_subject")]


class LoginToken(models.Model):
    """11편: 매직 링크·이메일 OTP. 원문은 메일로만 나가고 DB에는 해시만 남는다."""

    LINK, OTP = "link", "otp"
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    purpose = models.CharField(max_length=10)
    token_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    MAX_OTP_ATTEMPTS = 5

    @classmethod
    def issue(cls, user, purpose: str, raw: str, ttl_seconds: int) -> "LoginToken":
        cls.objects.filter(user=user, purpose=purpose, used_at__isnull=True).delete()   # 이전 것은 무효
        return cls.objects.create(user=user, purpose=purpose, token_hash=hash_key(raw),
                                  expires_at=timezone.now() + timedelta(seconds=ttl_seconds))

    def usable(self) -> bool:
        return self.used_at is None and self.expires_at > timezone.now()


class TOTPDevice(models.Model):
    """12편: 인증 앱(TOTP) 등록 정보. 비밀은 검증에 원문이 필요하므로 해시할 수 없다(운영에서는 암호화 저장)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    secret = models.CharField(max_length=64)
    confirmed = models.BooleanField(default=False)
    last_used_step = models.BigIntegerField(default=0)


class BackupCode(models.Model):
    """12편: 기기를 잃었을 때 쓰는 일회용 복구 코드. 해시로 저장."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code_hash = models.CharField(max_length=64)
    used_at = models.DateTimeField(null=True)


class Passkey(models.Model):
    """13편: 패스키. 서버는 공개키만 갖는다."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    credential_id = models.BinaryField(unique=True)
    public_key = models.BinaryField()
    sign_count = models.PositiveBigIntegerField(default=0)
