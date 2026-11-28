# SQLD

velog 시리즈 [SQLD 과목별 개념 정리](https://velog.io/@jun2k5/sqld-00-series-intro)의 실습 코드다. 글에 실은 결과 표와 연습 문제 정답은 모두 이 테스트가 Oracle Database Free 23에서 실행해 만든 것이다.

- 실습 데이터 `schema.sql`은 이 시리즈를 위해 새로 만든 값이다(DEPT 4, EMP 12, SALGRADE 5, ORDERS·ORDER_ITEM). 40번 부서는 사원이 없고, 1012번 사원은 부서가 없다.
- `sqld.py`가 결과를 표 문자열로 만들고(`(null)` 표시), 테스트는 `outputs/`에 글에 싣는 결과를 저장한다.
- 비밀번호는 모두 로컬 전용 테스트 값이다. 22편 권한 테스트는 SYSTEM 계정으로 임시 사용자를 만들고 끝나면 지운다.

## 실행

```bash
docker compose up -d          # gvenzl/oracle-free:23-slim, localhost:15210 (처음 기동은 1~2분)
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows. macOS/Linux는 .venv/bin/python
.venv/Scripts/python -m pytest -v
```

| # | 범위 | 주제 | 테스트 | 글 |
|---|---|---|---|---|
| 01 | 1과목 | 데이터 모델링의 이해 | - | [글](https://velog.io/@jun2k5/sqld-01-modeling) |
| 02 | 1과목 | 엔터티 | - | [글](https://velog.io/@jun2k5/sqld-02-entity) |
| 03 | 1과목 | 속성과 도메인 | - | [글](https://velog.io/@jun2k5/sqld-03-attribute) |
| 04 | 1과목 | 관계 | - | [글](https://velog.io/@jun2k5/sqld-04-relationship) |
| 05 | 1과목 | 식별자 | - | [글](https://velog.io/@jun2k5/sqld-05-identifier) |
| 06 | 1과목 | 정규화와 반정규화 | - | [글](https://velog.io/@jun2k5/sqld-06-normalization) |
| 07 | 1과목 | 데이터 모델과 SQL | [test_07_model_sql](tests/test_07_model_sql.py) | [글](https://velog.io/@jun2k5/sqld-07-model-and-sql) |
| 08 | SQL 기본 | 관계형 DB 개요와 SELECT | [test_08_select](tests/test_08_select.py) | [글](https://velog.io/@jun2k5/sqld-08-select) |
| 09 | SQL 기본 | 단일행 함수 | [test_09_functions](tests/test_09_functions.py) | [글](https://velog.io/@jun2k5/sqld-09-functions) |
| 10 | SQL 기본 | WHERE 절 | [test_10_where](tests/test_10_where.py) | [글](https://velog.io/@jun2k5/sqld-10-where) |
| 11 | SQL 기본 | GROUP BY·HAVING·ORDER BY | [test_11_group_order](tests/test_11_group_order.py) | [글](https://velog.io/@jun2k5/sqld-11-group-order) |
| 12 | SQL 기본 | 조인과 Oracle (+) | [test_12_join](tests/test_12_join.py) | [글](https://velog.io/@jun2k5/sqld-12-join) |
| 13 | SQL 기본 | 표준 조인 | [test_13_ansi_join](tests/test_13_ansi_join.py) | [글](https://velog.io/@jun2k5/sqld-13-ansi-join) |
| 14 | SQL 활용 | 서브쿼리와 뷰 | [test_14_subquery](tests/test_14_subquery.py) | [글](https://velog.io/@jun2k5/sqld-14-subquery) |
| 15 | SQL 활용 | 집합 연산자 | [test_15_set_ops](tests/test_15_set_ops.py) | [글](https://velog.io/@jun2k5/sqld-15-set-operators) |
| 16 | SQL 활용 | 그룹 함수 | [test_16_group_funcs](tests/test_16_group_funcs.py) | [글](https://velog.io/@jun2k5/sqld-16-group-functions) |
| 17 | SQL 활용 | 윈도우 함수 | [test_17_window](tests/test_17_window.py) | [글](https://velog.io/@jun2k5/sqld-17-window-functions) |
| 18 | SQL 활용 | Top-N 쿼리와 계층형 질의 | [test_18_topn_hier](tests/test_18_topn_hier.py) | [글](https://velog.io/@jun2k5/sqld-18-topn-hierarchy) |
| 19 | SQL 활용 | PIVOT·UNPIVOT, 정규 표현식 | [test_19_pivot_regex](tests/test_19_pivot_regex.py) | [글](https://velog.io/@jun2k5/sqld-19-pivot-regex) |
| 20 | 관리 구문 | DML과 MERGE | [test_20_dml](tests/test_20_dml.py) | [글](https://velog.io/@jun2k5/sqld-20-dml-merge) |
| 21 | 관리 구문 | TCL과 트랜잭션 | [test_21_tcl](tests/test_21_tcl.py) | [글](https://velog.io/@jun2k5/sqld-21-tcl) |
| 22 | 관리 구문 | DDL·제약 조건·DCL | [test_22_ddl_dcl](tests/test_22_ddl_dcl.py) | [글](https://velog.io/@jun2k5/sqld-22-ddl-dcl) |
| 23 | 마무리 | 헷갈리는 짝 총정리 | - | [글](https://velog.io/@jun2k5/sqld-23-review) |
| 24 | 마무리 | 직접 만든 모의고사 50문항 | [test_24_mock](tests/test_24_mock.py) | [글](https://velog.io/@jun2k5/sqld-24-mock-exam) |
