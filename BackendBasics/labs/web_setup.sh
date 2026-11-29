#!/bin/bash
# 04~06편 공통: 정적 파일, 인증서, nginx 설정
mkdir -p /srv/www/static /etc/lab-tls
echo '<h1>hello</h1>' > /srv/www/index.html
echo '<h1>new</h1>' > /srv/www/new.html
echo 'body { color: #333; }' > /srv/www/static/app.css
if [ ! -f /etc/lab-tls/server.crt ]; then
  cd /etc/lab-tls
  # 1) 실습용 CA
  openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=Lab Test CA" 2>/dev/null
  # 2) 서버 키와 CSR, 3) CA로 서명(SAN: lab.test, localhost)
  openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=lab.test" 2>/dev/null
  printf 'subjectAltName=DNS:lab.test,DNS:localhost\n' > san.ext
  openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 7 -extfile san.ext 2>/dev/null
fi
cp /lab/nginx_lab.conf /etc/nginx/sites-enabled/default
grep -q lab.test /etc/hosts || echo "127.0.0.1 lab.test" >> /etc/hosts
systemctl restart nginx
