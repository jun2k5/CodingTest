import requests


def test_django_user_password_is_hashed(alice):
    assert alice.password.startswith("argon2$")
    assert alice.check_password("correct horse battery staple")


def test_keycloak_discovery(kc):
    d = requests.get(f"{kc['BASE']}/realms/{kc['REALM']}/.well-known/openid-configuration", timeout=5).json()
    assert d["issuer"].endswith("/realms/demo") and "S256" in d["code_challenge_methods_supported"]
