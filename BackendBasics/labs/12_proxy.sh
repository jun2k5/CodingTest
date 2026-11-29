#!/bin/bash
# 12편: Nginx 리버스 프록시와 502·504
exec 2>&1
cp /lab/nginx_proxy.conf /etc/nginx/sites-enabled/shop
nginx -t 2>&1 | sed -E 's#/etc/nginx/nginx.conf#nginx.conf#'
systemctl restart nginx; : > /var/log/nginx/shop_access.log; : > /var/log/nginx/error.log
systemctl start shopapp; sleep 1
U="http://127.0.0.1/"; H="Host: shop.lab.test"
echo "## 1. 정상: 앱이 받은 X-Forwarded-For"
curl -s -H "$H" -H "X-Forwarded-For: 1.2.3.4" $U | python3 -c 'import json,sys; d=json.load(sys.stdin); print("앱이 본 X-Forwarded-For =", d["forwarded_for"])'
echo "## 2. 앱 직접 접속은 외부에서 막힌다(앱은 127.0.0.1에만 바인딩)"
ss -tlnp | awk '/:8000|:80 / {print $4}' | sort
echo "## 3. 앱을 멈추면"
systemctl stop shopapp
curl -s -o /dev/null -w '상태=%{http_code}\n' -H "$H" $U
echo "## 4. 앱이 느리면(/slow 5초, proxy_read_timeout 2초)"
systemctl start shopapp; sleep 1
curl -s -o /dev/null -w '%{http_code} %{time_total}\n' -H "$H" ${U}slow | awk '{printf "상태=%s 걸린 시간=%.1f초\n", $1, $2}'
echo "## 5. access log(upstream 정보)"
sed -E 's/rt=[0-9.]+/rt=X/; s/urt=[0-9.]+/urt=X/' /var/log/nginx/shop_access.log
echo "## 6. error log"
sed -E 's/^[0-9/: ]+\[/[/; s/\*[0-9]+ //; s/[0-9]+#[0-9]+: //; s/, client: .*//' /var/log/nginx/error.log
