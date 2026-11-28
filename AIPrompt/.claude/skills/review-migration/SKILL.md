---
name: review-migration
description: 새 마이그레이션을 적용하기 전에 검토한다. 잠금이 긴 작업, 데이터 손실, 되돌리기 가능 여부를 본다.
disable-model-invocation: true
allowed-tools: Read, Grep, Bash(.venv/Scripts/python manage.py sqlmigrate *), Bash(git diff *)
---

# 마이그레이션 검토

대상: $ARGUMENTS (없으면 `git diff`에 나온 새 마이그레이션 전부)

1. 마이그레이션 파일과 `sqlmigrate` 결과 SQL을 본다.
2. 다음을 표로 보고한다: 작업 종류, 데이터 손실 가능성(컬럼·테이블 삭제, 타입 축소), 큰 테이블 잠금 가능성(NOT NULL 컬럼 추가, 인덱스 생성), 역방향(reverse) 가능 여부.
3. 위험한 항목은 나눠서 적용하는 방법을 제안한다. 파일은 고치지 않는다.
