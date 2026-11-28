"""18편: 외부에서 Account를 바꾸면 CDC 이벤트 → 구독 트리거(AccountChangeTrigger)가 로그를 남기는지 확인.
결과는 outputs/18_cdc.txt."""
import time

from sfapi import call, save, session

s = session()
out = []

_, old = call(s, "GET", "query?q=SELECT+Id+FROM+Integration_Log__c+WHERE+Source__c='AccountCDC'")
for r in old["records"]:
    call(s, "DELETE", f"sobjects/Integration_Log__c/{r['Id']}")

_, created = call(s, "POST", "sobjects/Account", {"Name": "CDC 실습 고객"})
acc = created["id"]
call(s, "PATCH", f"sobjects/Account/{acc}", {"Industry": "Banking", "Rating": "Hot"})
call(s, "DELETE", f"sobjects/Account/{acc}")
out.append("REST로 생성 → 수정(Industry, Rating) → 삭제")

logs = []
for waited in range(0, 60, 3):
    _, q = call(s, "GET", "query?q=SELECT+Message__c+FROM+Integration_Log__c+WHERE+Source__c='AccountCDC'+ORDER+BY+CreatedDate,Id")
    logs = [r["Message__c"] for r in q["records"]]
    if len(logs) >= 3:
        break
    time.sleep(3)
out.append(f"구독 트리거가 남긴 로그 {len(logs)}건(몇 초 뒤 도착):")
out += [f"  {m}" for m in logs]
save("18_cdc.txt", out)
