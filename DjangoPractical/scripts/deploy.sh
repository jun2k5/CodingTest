#!/usr/bin/env bash
# 21·22편: 배포 스크립트. 서버(EC2)에서도 로컬에서도 같은 순서로 동작한다.
#   1) 새 버전 이미지 빌드(서버에서는 레지스트리에서 pull)
#   2) 마이그레이션
#   3) 앱 교체
#   4) 헬스 체크 — 실패하면 이전 버전으로 되돌린다
# 사용: scripts/deploy.sh <버전>   (예: scripts/deploy.sh v2)
set -euo pipefail

VERSION="${1:?버전을 넘겨야 한다}"
STATE_DIR=".deploy"
mkdir -p "$STATE_DIR"
PREVIOUS="$(cat "$STATE_DIR/current" 2>/dev/null || echo "")"
COMPOSE="docker compose --profile app"
HEALTH_TIMEOUT="${HEALTH_TIMEOUT:-60}"

log() { echo "[deploy] $*"; }

wait_healthy() {
  local deadline=$((SECONDS + HEALTH_TIMEOUT)) status
  while (( SECONDS < deadline )); do
    status="$(docker inspect --format '{{.State.Health.Status}}' dprac-app 2>/dev/null || echo missing)"
    [[ "$status" == "healthy" ]] && return 0
    sleep 2
  done
  return 1
}

log "새 버전 $VERSION 빌드 (이전: ${PREVIOUS:-없음})"
APP_VERSION="$VERSION" $COMPOSE build -q app

log "마이그레이션"
APP_VERSION="$VERSION" $COMPOSE run --rm --no-deps app python manage.py migrate --noinput -v 0

log "앱 교체"
APP_VERSION="$VERSION" $COMPOSE up -d --no-deps app nginx

if wait_healthy; then
  echo "$VERSION" > "$STATE_DIR/current"
  log "성공: $VERSION healthy"
  exit 0
fi

log "실패: $VERSION 헬스 체크 통과 못 함"
if [[ -n "$PREVIOUS" ]]; then
  log "롤백: $PREVIOUS 로 되돌림"
  APP_VERSION="$PREVIOUS" APP_FORCE_UNHEALTHY=0 $COMPOSE up -d --no-deps app
  wait_healthy && log "롤백 완료: $PREVIOUS healthy"
fi
exit 1
