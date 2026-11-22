from django.urls import path

from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from . import views_2fa, views_apikey, views_basic, views_jwt, views_magic, views_oidc, views_passkey, views_saml, views_session

urlpatterns = [
    path("basic/me/", views_basic.BasicMeView.as_view()),
    path("session/csrf/", views_session.csrf),
    path("session/login/", views_session.session_login),
    path("session/me/", views_session.session_me),
    path("session/logout/", views_session.session_logout),
    path("jwt/token/", TokenObtainPairView.as_view()),
    path("jwt/refresh/", TokenRefreshView.as_view()),
    path("jwt/logout/", TokenBlacklistView.as_view()),
    path("jwt/me/", views_jwt.JwtMeView.as_view()),
    path("apikey/me/", views_apikey.ApiKeyMeView.as_view()),
    path("oidc/login/", views_oidc.oidc_login),
    path("oidc/callback/", views_oidc.oidc_callback),
    path("saml/login/", views_saml.saml_login),
    path("saml/acs/", views_saml.saml_acs),
    path("magic/request/", views_magic.magic_request),
    path("magic/verify/", views_magic.magic_verify_page),
    path("magic/confirm/", views_magic.magic_verify),
    path("otp/request/", views_magic.otp_request),
    path("otp/verify/", views_magic.otp_verify),
    path("2fa/setup/", views_2fa.setup),
    path("2fa/confirm/", views_2fa.confirm),
    path("2fa/login/", views_2fa.login_password),
    path("2fa/verify/", views_2fa.login_otp),
    path("2fa/backup/", views_2fa.login_backup),
    path("passkey/register/options/", views_passkey.register_options),
    path("passkey/register/verify/", views_passkey.register_verify),
    path("passkey/login/options/", views_passkey.login_options),
    path("passkey/login/verify/", views_passkey.login_verify),
]
