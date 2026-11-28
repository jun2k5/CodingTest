"""14편: 외부에서 REST API로 Salesforce 다루기. 결과는 outputs/14_rest.txt."""
from sfapi import API, ApiError, call, save, session

s = session()
out = []

status, versions = call(s, "GET", "/services/data/")
out.append(f"GET /services/data/ → {status}, 최신 API 버전 {versions[-1]['version']}")

status, limits = call(s, "GET", "limits")
daily = limits["DailyApiRequests"]
out.append(f"GET limits → {status}, DailyApiRequests 한도 {daily['Max']} (남은 수는 실행마다 다름)")

# 생성
status, created = call(s, "POST", "sobjects/Account", {"Name": "REST 고객", "External_Id__c": "REST-1"})
acc_id = created["id"]
out.append(f"POST sobjects/Account → {status}, success={created['success']}")

# 일부 수정(PATCH는 본문이 없는 204)
status, _ = call(s, "PATCH", f"sobjects/Account/{acc_id}", {"Industry": "Banking"})
out.append(f"PATCH sobjects/Account/{{id}} → {status}")

# 외부 ID upsert: 있으면 수정(200), 없으면 생성(201)
status, body = call(s, "PATCH", "sobjects/Account/External_Id__c/REST-1", {"Name": "REST 고객(수정)"})
out.append(f"PATCH sobjects/Account/External_Id__c/REST-1 (있음) → {status}, created={body['created']}")
status, body = call(s, "PATCH", "sobjects/Account/External_Id__c/REST-2", {"Name": "REST 고객 2"})
out.append(f"PATCH sobjects/Account/External_Id__c/REST-2 (없음) → {status}, created={body['created']}")

# SOQL 조회
status, q = call(s, "GET", "query?q=" + "SELECT+Name,Industry+FROM+Account+WHERE+External_Id__c+LIKE+'REST-%25'+ORDER+BY+Name")
out.append(f"GET query → {status}, totalSize={q['totalSize']}, done={q['done']}")
for r in q["records"]:
    out.append(f"  {r['Name']} / {r['Industry']}")

# 오류 응답 모양
try:
    call(s, "POST", "sobjects/Account", {"Industry": "Retail"})
except ApiError as e:
    err = e.body[0]
    out.append(f"POST (Name 없음) → {e.status}, errorCode={err['errorCode']}, fields={err['fields']}")

# composite: 요청 여러 개를 한 번에, 앞 결과를 참조(@{ref.id})
status, comp = call(s, "POST", "composite", {
    "allOrNone": True,
    "compositeRequest": [
        {"method": "POST", "url": f"/services/data/{API}/sobjects/Account", "referenceId": "acc",
         "body": {"Name": "COMP 고객", "External_Id__c": "REST-3"}},
        {"method": "POST", "url": f"/services/data/{API}/sobjects/Contact", "referenceId": "con",
         "body": {"LastName": "담당자", "AccountId": "@{acc.id}"}},
    ]})
out.append(f"POST composite → {status}, 하위 응답 " + ", ".join(f"{r['referenceId']}={r['httpStatusCode']}"
                                                         for r in comp["compositeResponse"]))

# 정리
status, q = call(s, "GET", "query?q=SELECT+Id+FROM+Account+WHERE+External_Id__c+LIKE+'REST-%25'")
for r in q["records"]:
    call(s, "DELETE", f"sobjects/Account/{r['Id']}")
out.append(f"DELETE {len(q['records'])}건 → 204")

save("14_rest.txt", out)
