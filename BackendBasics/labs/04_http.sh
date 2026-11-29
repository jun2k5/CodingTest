#!/bin/bash
# 04편: HTTP 메시지를 소켓으로 직접 주고받는다
exec 2>&1
bash /lab/web_setup.sh
send() { python3 /lab/raw_http.py "$1"; }
echo "## 1. GET (요청 원문 → 응답 원문)"
send $'GET / HTTP/1.1\r\nHost: lab.test\r\nConnection: close\r\n\r\n'
echo "## 2. Host 헤더 없는 HTTP/1.1"
send $'GET / HTTP/1.1\r\nConnection: close\r\n\r\n' | grep -E '^< HTTP'
echo "## 3. HEAD: 헤더만"
send $'HEAD /new.html HTTP/1.1\r\nHost: lab.test\r\nConnection: close\r\n\r\n' | grep -E '^(<|HTTP|Content-Length|본문)'
echo "## 4. 상태 코드 모음"
for req in "GET /new.html" "GET /old" "GET /nope" "POST /new.html" "DELETE /api/x"; do
  printf '%-16s → ' "$req"
  curl -s -o /dev/null -w '%{http_code}\n' -X "${req%% *}" "http://lab.test:8080${req#* }"
done
echo "## 5. 연결 하나로 요청 두 번(keep-alive)"
curl -sv http://lab.test:8080/ http://lab.test:8080/new.html -o /dev/null -o /dev/null 2>&1 | grep -E 'Connected|Re-using|left intact' | sed -E 's/#[0-9]+/#N/g; s/\(([0-9.]+)\)/(IP)/'
