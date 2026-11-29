#!/bin/bash
# 01편: https://example.com 요청 한 번을 단계별로 본다(example.com은 예시용 예약 도메인)
exec 2>&1
echo "## 1. DNS: 이름 → IP (TTL과 IP는 실행마다 다를 수 있음)"
dig +noall +answer example.com A | awk '{print $1, "TTL="$2, $4, $5}'
echo "## 2~4. curl -v 로 본 TCP 연결, TLS, HTTP"
curl -sv -o /dev/null https://example.com/ 2>&1 \
  | grep -E '^\* (Connected to|SSL connection using|ALPN: server accepted)|^\*  (subject:|subjectAltName:|issuer:|SSL certificate verify)|^> (GET|Host:)|^< (HTTP/|content-type:)' \
  | sed -E 's/\(([0-9a-f:.]+)\) port/(IP) port/'
