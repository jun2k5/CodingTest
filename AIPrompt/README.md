# AIPrompt — Claude Code·Codex로 Django 개발하기 예제

velog 시리즈 [Claude Code·Codex로 Django 개발하기](https://velog.io/@jun2k5/aiprompt-00-series-intro)의 예제 프로젝트다.
작은 주문 API(Django 5.2 + DRF)와, 두 도구에 맞춘 규칙 파일·권한·훅·스킬 예시를 담았다.

## 실행

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # macOS·Linux는 .venv/bin/python
.venv/Scripts/python -m pytest -q
```

## 구성

| 경로 | 내용 | 글 |
|---|---|---|
| `orders/` | Product·Order·OrderItem, 로그인 사용자 주문 조회 API | 05 |
| `orders/tests/test_orders_api.py` | 권한, 합계, 쿼리 수 상한 | 06, 08 |
| `orders/tests/test_hook.py` | 마이그레이션 편집 차단 훅 테스트 | 10 |
| `CLAUDE.md`, `AGENTS.md` | 규칙 파일 | 03 |
| `.claude/settings.json` | allow·ask·deny 규칙, PreToolUse 훅 | 12 |
| `.claude/skills/`, `.agents/skills/` | 스킬(add-endpoint, review-migration) | 13 |
| `.claude/agents/django-reviewer.md` | 리뷰 서브에이전트 | 09 |
| `.codex/config.toml` | Codex 승인·샌드박스·MCP | 12, 16 |
| `.mcp.json` | Claude Code 프로젝트 MCP | 16 |
| `.github/workflows/claude.yml` | `@claude` GitHub Actions 예시 | 14 |
| `scripts/block_applied_migration_edit.py` | 기존 마이그레이션 편집 차단 훅 | 10, 12 |
| `scripts/review_diff.sh` | 비대화형 리뷰 예시(실행 확인 안 함) | 14 |

도구 기능은 2026-11-28 기준 공식 문서로 확인했다. 설정 파일 경로는 Windows 가상환경(`.venv/Scripts/python`) 기준이다.
