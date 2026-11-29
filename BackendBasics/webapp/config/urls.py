from django.contrib import admin
from django.urls import path

from shop import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cookies/", views.set_cookies),
    path("api/cors/data/", views.cors_data),
    path("api/cors/csrf/", views.csrf_token),
    path("vuln/orders/<int:order_id>/", views.vuln_order_detail),
    path("orders/<int:order_id>/", views.safe_order_detail),
    path("vuln/preview/", views.vuln_fetch_preview),
    path("preview/", views.safe_fetch_preview),
    path("vuln/search/", views.vuln_search),
    path("search/", views.safe_search),
    path("vuln/hello/", views.vuln_hello),
    path("hello/", views.safe_hello),
    path("csrf/", views.csrf_token),
    path("address/", views.change_address),
    path("vuln/address/", views.vuln_change_address),
    path("login/", views.login_view),
]
