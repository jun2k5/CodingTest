# 17편: 멀티 스테이지 빌드.
# 1단계(builder)에서 의존성을 가상환경에 설치하고, 2단계에는 그 결과와 코드만 복사한다.

FROM python:3.13-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
# 코드보다 requirements를 먼저 복사한다. 코드만 바뀌면 이 층은 캐시를 그대로 쓴다.
COPY requirements.txt .
RUN pip install -r requirements.txt

FROM python:3.13-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_DEBUG=0
RUN groupadd --system app && useradd --system --gid app --home /app app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app . .
# collectstatic은 설정을 읽으므로 빌드용 임시 값을 준다(실행 때는 환경 변수로 받는다).
RUN DJANGO_SECRET_KEY=build-only DB_PASSWORD=x S3_ACCESS_KEY=x S3_SECRET_KEY=x \
    DJANGO_ALLOWED_HOSTS=localhost python manage.py collectstatic --noinput -v 0 \
    && chown -R app:app /app/staticfiles
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", \
     "--access-logfile", "-", "--timeout", "30"]
