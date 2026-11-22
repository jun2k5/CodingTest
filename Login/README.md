# Login

velog 시리즈 [로그인 방식 정리](https://velog.io/@jun2k5/login-00-series-intro)의 예제 코드다. 로그인 방식마다 원리를 순수 Python으로 짧게 구현하고(`principles/`, **학습용 — 실무 사용 금지**), 실제 구현은 Django와 검증된 라이브러리로 만들어(`accounts/`) pytest로 확인한다.

- OAuth 2.0·OIDC·SAML은 로컬 Docker의 Keycloak 26을 인증 서버로 쓴다(`keycloak/demo-realm.json`). 모든 비밀번호·시크릿은 로컬 전용 테스트 값이다.
- 패스키는 실제 브라우저·기기 대신 테스트용 소프트웨어 인증기(`principles/soft_authenticator.py`)로 서버 검증만 확인했다.

## 실행

```bash
docker compose up -d                      # Keycloak, http://127.0.0.1:18080 (준비까지 30초 안팎)
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows. macOS/Linux는 .venv/bin/python
.venv/Scripts/python manage.py migrate
.venv/Scripts/python -m pytest -v
```

| # | 주제 | 원리(학습용) | 실제 구현 | 테스트 | 글 |
|---|---|---|---|---|---|
| 01 | 비밀번호 저장 | [password.py](principles/password.py) | `PASSWORD_HASHERS`(Argon2), [bench_hash](tools/bench_hash.py) | [test_01](tests/test_01_password.py) | [글](https://velog.io/@jun2k5/login-01-password-storage) |
| 02 | HTTP Basic | [basic.py](principles/basic.py) | [views_basic.py](accounts/views_basic.py) | [test_02](tests/test_02_basic.py) | [글](https://velog.io/@jun2k5/login-02-http-basic) |
| 03 | 세션과 쿠키 | [session.py](principles/session.py) | [views_session.py](accounts/views_session.py) | [test_03](tests/test_03_session.py) | [글](https://velog.io/@jun2k5/login-03-session-cookie) |
| 04 | CSRF·세션 고정·로그아웃 | [session.py](principles/session.py) | [views_session.py](accounts/views_session.py) | [test_04](tests/test_04_session_attacks.py) | [글](https://velog.io/@jun2k5/login-04-session-attacks) |
| 05 | JWT 원리 | [jwt_min.py](principles/jwt_min.py) | PyJWT | [test_05](tests/test_05_jwt_principles.py) | [글](https://velog.io/@jun2k5/login-05-jwt-principles) |
| 06 | JWT 실무 | - | simplejwt, [views_jwt.py](accounts/views_jwt.py) | [test_06](tests/test_06_jwt_practice.py) | [글](https://velog.io/@jun2k5/login-06-jwt-practice) |
| 07 | API 키 | [apikey.py](principles/apikey.py) | [models.py](accounts/models.py) `ApiKey`, [auth_apikey.py](accounts/auth_apikey.py) | [test_07](tests/test_07_apikey.py) | [글](https://velog.io/@jun2k5/login-07-api-key) |
| 08 | OAuth 2.0 + PKCE | [oauth.py](principles/oauth.py) | Keycloak | [test_08](tests/test_08_oauth.py) | [글](https://velog.io/@jun2k5/login-08-oauth2) |
| 09 | OIDC 소셜 로그인 | - | Authlib, [views_oidc.py](accounts/views_oidc.py) | [test_09](tests/test_09_oidc.py) | [글](https://velog.io/@jun2k5/login-09-oidc) |
| 10 | SAML SSO | [saml.py](principles/saml.py) | python3-saml, [views_saml.py](accounts/views_saml.py) | [test_10](tests/test_10_saml.py) | [글](https://velog.io/@jun2k5/login-10-saml) |
| 11 | 매직 링크·이메일 OTP | [onetime.py](principles/onetime.py) | [views_magic.py](accounts/views_magic.py) | [test_11](tests/test_11_magic_otp.py) | [글](https://velog.io/@jun2k5/login-11-magic-link-otp) |
| 12 | TOTP 2단계 인증 | [totp.py](principles/totp.py) | pyotp, [views_2fa.py](accounts/views_2fa.py) | [test_12](tests/test_12_totp.py) | [글](https://velog.io/@jun2k5/login-12-totp) |
| 13 | 패스키(WebAuthn) | [soft_authenticator.py](principles/soft_authenticator.py) | py_webauthn, [views_passkey.py](accounts/views_passkey.py) | [test_13](tests/test_13_passkey.py) | [글](https://velog.io/@jun2k5/login-13-passkey) |
| 14 | 비교표와 상황별 선택 | - | - | - | [글](https://velog.io/@jun2k5/login-14-comparison) |
