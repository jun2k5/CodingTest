"""19편: 외부 고객 DB(SQLite) → Salesforce Account ETL.

추출(Extract): legacy.db의 customers 테이블
변환(Transform): 이름 공백 정리, 업종 코드 → Salesforce 선택 목록 값, 필수값 검사(실패 행은 적재하지 않고 기록)
적재(Load): sObject Collections upsert(외부 ID, 200건씩, allOrNone=false), 일시 오류는 지수 백오프 재시도
기록(Log): 실행 결과를 Integration_Log__c에 남긴다

사용: python etl_customers.py [--simulate-503]   (--simulate-503: 첫 요청을 503으로 흉내 내 재시도 동작을 보인다)
"""
import sqlite3
import sys
from pathlib import Path

import sfapi
from sfapi import call, call_with_retry, save, session

DB = Path(__file__).with_name("legacy.db")
INDUSTRY = {"BNK": "Banking", "RTL": "Retail", "EDU": "Education", "TEC": "Technology"}
CHUNK = 200


def build_source():
    """원본 시스템 역할의 SQLite. 무작위 값 없이 만들어 실행마다 같다."""
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE customers (cust_no TEXT PRIMARY KEY, name TEXT, industry_code TEXT)")
    rows = []
    for i in range(1, 451):
        code = ["BNK", "RTL", "EDU", "TEC"][i % 4]
        name = f"  레거시 고객 {i:03d}  "
        if i in (7, 77):
            name = "   "          # 이름 없음 → 변환 단계에서 걸러짐
        if i == 123:
            code = "ZZZ"          # 모르는 업종 코드 → 업종 비움
        rows.append((f"L-{i:03d}", name, code))
    con.executemany("INSERT INTO customers VALUES (?, ?, ?)", rows)
    con.commit()
    con.close()


def extract():
    con = sqlite3.connect(DB)
    rows = con.execute("SELECT cust_no, name, industry_code FROM customers ORDER BY cust_no").fetchall()
    con.close()
    return rows


def transform(rows):
    good, rejected, unknown_codes = [], [], set()
    for cust_no, name, code in rows:
        name = (name or "").strip()
        if not name:
            rejected.append((cust_no, "이름 없음"))
            continue
        rec = {"attributes": {"type": "Account"}, "External_Id__c": cust_no, "Name": name}
        if code in INDUSTRY:
            rec["Industry"] = INDUSTRY[code]
        else:
            unknown_codes.add(code)
        good.append(rec)
    return good, rejected, unknown_codes


def load(s, records, log):
    created = updated = failed = 0
    errors = []
    for start in range(0, len(records), CHUNK):
        chunk = records[start:start + CHUNK]
        _, results = call_with_retry(s, "PATCH", "composite/sobjects/Account/External_Id__c",
                                     {"allOrNone": False, "records": chunk}, log=log)
        for rec, r in zip(chunk, results):
            if r["success"]:
                created += r["created"]
                updated += not r["created"]
            else:
                failed += 1
                errors.append((rec["External_Id__c"], r["errors"][0]["statusCode"]))
    return created, updated, failed, errors


def run(simulate_503: bool):
    s = session()
    lines = []
    if simulate_503:  # 시뮬레이션: 첫 PATCH 한 번만 503을 돌려준다(실제 장애가 아님)
        real = sfapi.call
        state = {"left": 1}

        def flaky(sess, method, path, body=None, **kw):
            if method == "PATCH" and state["left"]:
                state["left"] -= 1
                raise sfapi.ApiError(503, [{"errorCode": "SERVER_UNAVAILABLE", "message": "시뮬레이션"}])
            return real(sess, method, path, body, **kw)
        sfapi.call = flaky

    rows = extract()
    good, rejected, unknown = transform(rows)
    lines.append(f"추출 {len(rows)}건 → 변환 통과 {len(good)}, 제외 {len(rejected)} {rejected}, 모르는 업종 코드 {sorted(unknown)}")
    created, updated, failed, errors = load(s, good, log=lines.append)
    lines.append(f"적재: 생성 {created}, 수정 {updated}, 실패 {failed} {errors}")
    status = "Success" if not (rejected or failed) else "Partial"
    call(s, "POST", "sobjects/Integration_Log__c", {
        "Source__c": "etl_customers", "Status__c": status, "Record_Count__c": created + updated,
        "Message__c": f"created={created} updated={updated} failed={failed} rejected={len(rejected)}"})
    lines.append(f"연동 로그 기록: Status={status}")
    if simulate_503:
        sfapi.call = real
    return lines


if __name__ == "__main__":
    if "--cleanup" in sys.argv:
        s = session()
        ids = []
        _, q = call(s, "GET", "query?q=SELECT+Id+FROM+Account+WHERE+External_Id__c+LIKE+'L-%25'")
        ids += [r["Id"] for r in q["records"]]
        while q.get("nextRecordsUrl"):
            _, q = call(s, "GET", q["nextRecordsUrl"])
            ids += [r["Id"] for r in q["records"]]
        for start in range(0, len(ids), 200):
            call(s, "DELETE", "composite/sobjects?ids=" + ",".join(ids[start:start + 200]) + "&allOrNone=false")
        print(f"정리 {len(ids)}건 삭제")
        sys.exit(0)
    build_source()
    out = ["[1차 실행]"] + run(simulate_503="--simulate-503" in sys.argv)
    out += ["", "[같은 원본으로 2차 실행: 중복 생성 없이 수정만]"] + run(simulate_503=False)
    save("19_etl.txt", out)
