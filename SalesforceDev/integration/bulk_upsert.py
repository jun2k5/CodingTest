"""15편: Bulk API 2.0으로 CSV 2,000행을 외부 ID 기준 upsert. 결과는 outputs/15_bulk.txt."""
import csv
import io
import time

from sfapi import call, save, session

N = 2000
BAD_ROWS = {500, 1500}  # 이름을 비워 실패시킬 행

s = session()
out = []

buf = io.StringIO()
w = csv.writer(buf, lineterminator="\n")
w.writerow(["External_Id__c", "Name", "Industry"])
for i in range(N):
    w.writerow([f"BULK-{i:04d}", "" if i in BAD_ROWS else f"벌크 고객 {i:04d}", "Retail" if i % 2 else "Banking"])
data = buf.getvalue().encode("utf-8")
out.append(f"CSV {N}행, {len(data):,}바이트(실패 의도 행 {sorted(BAD_ROWS)})")

# 1) 작업 생성
status, job = call(s, "POST", "jobs/ingest", {
    "object": "Account", "operation": "upsert", "externalIdFieldName": "External_Id__c",
    "contentType": "CSV", "lineEnding": "LF"})
job_id = job["id"]
out.append(f"1) POST jobs/ingest → {status}, state={job['state']}")

# 2) 데이터 올리기(PUT, CSV 본문)
status, _ = call(s, "PUT", f"jobs/ingest/{job_id}/batches", raw=data, content_type="text/csv", accept="*/*")
out.append(f"2) PUT jobs/ingest/{{id}}/batches → {status}")

# 3) 업로드 완료 알리기
status, job = call(s, "PATCH", f"jobs/ingest/{job_id}", {"state": "UploadComplete"})
out.append(f"3) PATCH state=UploadComplete → {status}, state={job['state']}")

# 4) 끝날 때까지 상태 조회
seen = []
for _ in range(120):
    _, info = call(s, "GET", f"jobs/ingest/{job_id}")
    if not seen or seen[-1] != info["state"]:
        seen.append(info["state"])
    if info["state"] in ("JobComplete", "Failed", "Aborted"):
        break
    time.sleep(2)
out.append(f"4) 상태 변화: {' → '.join(seen)}")
out.append(f"   처리 {info['numberRecordsProcessed']}행, 실패 {info['numberRecordsFailed']}행")

# 5) 실패 행(CSV: sf__Id, sf__Error, 원래 컬럼)
_, failed = call(s, "GET", f"jobs/ingest/{job_id}/failedResults/", accept="text/csv")
rows = list(csv.DictReader(io.StringIO(failed)))
for r in rows:
    out.append(f"5) 실패 {r['External_Id__c']}: {r['sf__Error']}")

# 6) 같은 CSV를 다시 올리면 모두 '수정'(sf__Created=false)
_, job2 = call(s, "POST", "jobs/ingest", {"object": "Account", "operation": "upsert",
                                          "externalIdFieldName": "External_Id__c", "contentType": "CSV",
                                          "lineEnding": "LF"})
call(s, "PUT", f"jobs/ingest/{job2['id']}/batches", raw=data, content_type="text/csv", accept="*/*")
call(s, "PATCH", f"jobs/ingest/{job2['id']}", {"state": "UploadComplete"})
for _ in range(120):
    _, info2 = call(s, "GET", f"jobs/ingest/{job2['id']}")
    if info2["state"] in ("JobComplete", "Failed", "Aborted"):
        break
    time.sleep(2)
_, ok = call(s, "GET", f"jobs/ingest/{job2['id']}/successfulResults/", accept="text/csv")
created = [r["sf__Created"] for r in csv.DictReader(io.StringIO(ok))]
out.append(f"6) 같은 CSV 재업로드: 성공 {len(created)}행 중 생성 {created.count('true')}, 수정 {created.count('false')}")

# 정리: Bulk 삭제 작업(Id CSV)
_, q = call(s, "GET", "query?q=SELECT+Id+FROM+Account+WHERE+External_Id__c+LIKE+'BULK-%25'")
ids = [r["Id"] for r in q["records"]]
while q.get("nextRecordsUrl"):
    _, q = call(s, "GET", q["nextRecordsUrl"])
    ids += [r["Id"] for r in q["records"]]
_, dj = call(s, "POST", "jobs/ingest", {"object": "Account", "operation": "delete", "contentType": "CSV",
                                        "lineEnding": "LF"})
call(s, "PUT", f"jobs/ingest/{dj['id']}/batches", raw=("Id\n" + "\n".join(ids) + "\n").encode(),
     content_type="text/csv", accept="*/*")
call(s, "PATCH", f"jobs/ingest/{dj['id']}", {"state": "UploadComplete"})
for _ in range(120):
    _, di = call(s, "GET", f"jobs/ingest/{dj['id']}")
    if di["state"] in ("JobComplete", "Failed", "Aborted"):
        break
    time.sleep(2)
out.append(f"정리: 조회 {len(ids)}건(쿼리 페이지를 nextRecordsUrl로 이어 받음), delete 작업 {di['state']}, 처리 {di['numberRecordsProcessed']}")

save("15_bulk.txt", out)
