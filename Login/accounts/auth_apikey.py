"""07편: DRF 인증 클래스. 헤더 'Authorization: Api-Key <키>'."""
from rest_framework import authentication, exceptions

from .models import ApiKey


class ApiKeyAuthentication(authentication.BaseAuthentication):
    keyword = "Api-Key"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header.startswith(self.keyword + " "):
            return None                          # 이 방식의 요청이 아니다 → 다른 인증 클래스에 넘긴다
        key = ApiKey.verify(header[len(self.keyword) + 1:])
        if key is None:
            raise exceptions.AuthenticationFailed("유효하지 않은 API 키")
        return key.user, key

    def authenticate_header(self, request):
        return self.keyword
