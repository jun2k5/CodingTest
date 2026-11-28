from django.contrib import admin
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView

from core.views import healthz, readyz

api = [
    path("", include("board.urls")),
    path("", include("uploads.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", healthz),
    path("readyz", readyz),
    re_path(r"^api/(?P<version>v1|v2)/", include(api)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
]
