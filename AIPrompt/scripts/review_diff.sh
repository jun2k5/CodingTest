#!/usr/bin/env bash
# 비대화형 리뷰 예시. 결과는 review/ 아래 파일로 남긴다.
set -euo pipefail
mkdir -p review
git diff origin/main...HEAD > review/diff.patch

# Claude Code: 읽기 도구만 허용, 턴·비용 상한
claude -p "review/diff.patch의 Django 변경을 리뷰해. 권한, N+1, 마이그레이션, 테스트 누락만 본다. 파일:줄 — 문제 형식으로." \
  --allowedTools "Read,Grep,Glob" --max-turns 5 --max-budget-usd 1 \
  --output-format json > review/claude.json

# Codex: 읽기 전용 샌드박스, 마지막 메시지만 파일로
codex exec --sandbox read-only -o review/codex.md \
  "review/diff.patch의 Django 변경을 리뷰해. 권한, N+1, 마이그레이션, 테스트 누락만 본다."
