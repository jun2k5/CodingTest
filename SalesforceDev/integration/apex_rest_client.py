"""17편: 직접 만든 Apex REST 서비스(/services/apexrest/account-sync)를 외부에서 호출. 결과는 outputs/17_apexrest.txt."""
import json

from sfapi import ApiError, call, save, session

s = session()
out = []
BASE = "/services/apexrest/account-sync"

status, rows = call(s, "POST", BASE, {"accounts": [
    {"externalId": "AR-1", "name": "에이펙스 REST 고객", "industry": "Retail"},
    {"externalId": "AR-2", "name": "두 번째 고객"},
]})
out.append(f"POST {BASE} (2건) → {status}")
out += [f"  {r['externalId']}: {r['result']}" for r in rows]

# 일부 실패는 207(Multi-Status). 2xx라서 예외가 아니므로 행별 결과를 직접 확인한다.
status, rows = call(s, "POST", BASE, {"accounts": [{"externalId": "AR-1", "name": "수정됨"}, {"externalId": "AR-3"}]})
out.append(f"POST (industry 없이 수정 + 이름 없는 새 행) → {status}")
out += [f"  {r['externalId']}: {r['result']}" + (f" ({r['message']})" if r.get("message") else "") for r in rows]

try:
    call(s, "POST", BASE, {"accounts": [{"externalId": "AR-4", "name": "x", "phone": "010"}]})
except ApiError as e:
    out.append(f"POST (정의하지 않은 필드 phone) → {e.status}: {e.body[0]['message'][:40]}…")

status, one = call(s, "GET", f"{BASE}/AR-1")
out.append(f"GET {BASE}/AR-1 → {status}, {json.dumps({k: one[k] for k in ('externalId', 'name', 'industry')}, ensure_ascii=False)}")
try:
    call(s, "GET", f"{BASE}/NOPE")
except ApiError as e:
    out.append(f"GET {BASE}/NOPE → {e.status}, error={e.body['error']}")

_, q = call(s, "GET", "query?q=SELECT+Id+FROM+Account+WHERE+External_Id__c+LIKE+'AR-%25'")
for r in q["records"]:
    call(s, "DELETE", f"sobjects/Account/{r['Id']}")
out.append(f"정리 {len(q['records'])}건 삭제")
save("17_apexrest.txt", out)
