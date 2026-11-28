# SalesforceDev — Salesforce 개발 심화 예제

velog 시리즈 [Salesforce 개발 심화](https://velog.io/@jun2k5/sfdev-00-series-intro)의 예제 SFDX 프로젝트다.
Apex(트랜잭션, 트리거, 보안, 비동기, Platform Event), Apex 테스트, 외부 연동(REST, Bulk API 2.0, Named Credential, Apex REST, CDC, ETL)을 스크래치 org에서 실행해 확인했다.

## 실행

```bash
sf org create scratch --definition-file config/project-scratch-def.json \
  --target-dev-hub <Dev Hub 별칭> --alias sfdev --duration-days 7 --set-default
sf project deploy start --target-org sfdev
sf org assign permset --name SF_Dev_Practice --target-org sfdev

# Apex 테스트(전체)
sf apex run test --test-level RunLocalTests --code-coverage --result-format human --target-org sfdev

# 글의 실행 결과 만들기
python tools/sfrun.py apex scripts/apex/01_transaction.apex      # → outputs/01_transaction.txt
python tools/sfrun.py test 05 AccountTriggerHandlerTest           # → outputs/05_tests.txt
cd integration && python rest_basics.py                           # → outputs/14_rest.txt

sf org delete scratch --target-org sfdev
```

외부 연동 스크립트(`integration/`)는 표준 라이브러리만 쓰고, sf CLI의 `org auth show-access-token`으로 토큰을 받는다. 토큰은 출력하지 않는다.

## 구성

| 경로 | 내용 | 글 |
|---|---|---|
| `force-app/main/default/classes` | 서비스·핸들러·배치·REST 리소스와 테스트 | 01~19 |
| `force-app/main/default/triggers` | Account·Opportunity·Order_Event__e·AccountChangeEvent 트리거 | 05, 06, 11, 18 |
| `force-app/main/default/objects` | 외부 ID 등 Account 필드, Integration_Log__c(Private), Order_Event__e | 03, 08, 11, 19 |
| `force-app/main/default/namedCredentials`, `externalCredentials` | 공개 환율 API(open.er-api.com) | 16 |
| `force-app/main/default/platformEventChannelMembers` | Account CDC 켜기 | 18 |
| `scripts/apex` | 익명 Apex 실습·모의 문제 검증 | 01~11, 16, 22, 23 |
| `integration` | Python 연동(REST, Bulk, Apex REST, CDC 확인, ETL) | 14~19 |
| `tools/sfrun.py` | 실행 결과를 `outputs/`에 저장 | 전체 |
| `outputs` | 글에 실린 실행 결과 | 전체 |

## 참고

- 클래스 API 버전은 67.0이다. 67.0부터 Apex 데이터베이스 작업의 기본값이 사용자 모드라서 권한 관련 동작이 이전 버전과 다르다(08편).
- 결과: Apex 테스트 51개 통과, org 전체 커버리지 92%(2026-11-29).
