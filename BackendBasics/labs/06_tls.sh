#!/bin/bash
# 06편: 인증서 체인과 검증 실패
exec 2>&1
bash /lab/web_setup.sh
cd /etc/lab-tls
echo "## 1. 서버 인증서 내용"
openssl x509 -in server.crt -noout -subject -issuer -ext subjectAltName | sed -E 's/^ +//'
echo "## 2. CA를 모르는 클라이언트"
curl -s https://lab.test:8443/ -o /dev/null; echo "curl 종료 코드=$?"
curl -sS https://lab.test:8443/ -o /dev/null 2>&1 | head -1 | sed -E 's/^curl: //'
echo "## 3. 실습 CA를 신뢰하도록 지정(--cacert)"
curl -s --cacert ca.crt https://lab.test:8443/ -w '상태=%{http_code}\n' -o /dev/null
echo "## 4. 인증서에 없는 이름(wrong.test)으로 접속"
curl -sS --cacert ca.crt --resolve wrong.test:8443:127.0.0.1 https://wrong.test:8443/ -o /dev/null 2>&1 | head -1 | sed -E 's/^curl: //'
echo "## 5. 서버는 TLS 1.3만 허용, 클라이언트는 1.2까지만"
curl -sS --cacert ca.crt --tls-max 1.2 https://lab.test:8443/ -o /dev/null 2>&1 | head -1 | sed -E 's/^curl: //'
echo "## 6. 협상 결과(openssl s_client)"
echo | openssl s_client -connect lab.test:8443 -servername lab.test -CAfile ca.crt -brief 2>&1 | grep -E 'Protocol version|Ciphersuite|Verification|Peer certificate'
echo "## 7. 체인 검증"
openssl verify -CAfile ca.crt server.crt
