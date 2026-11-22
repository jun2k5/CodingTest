"""02편 실제 구현: DRF BasicAuthentication. 요청마다 Authorization 헤더로 아이디·비밀번호를 보낸다."""
from rest_framework.authentication import BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class BasicMeView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"username": request.user.username})
