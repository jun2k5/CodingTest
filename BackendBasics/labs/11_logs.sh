#!/bin/bash
# 11편: journalctl과 logrotate
exec 2>&1
systemctl restart shopapp; sleep 1
curl -s -o /dev/null http://127.0.0.1:8000/crash; sleep 2
echo "## 1. 최근 로그(-u, -n)"
journalctl -u shopapp -n 4 --no-pager -o cat | sed -E 's/pid=[0-9]+/pid=N/'
echo "## 2. 우선순위로 거르기(-p err): 앱이 찍은 'ERROR' 줄이 있나"
journalctl -u shopapp -p err --no-pager -o cat | sed -E 's/pid=[0-9]+/pid=N/' | sort -u
echo "## 3. 앱 로그 한 줄의 PRIORITY 필드"
journalctl -u shopapp --no-pager -o json | grep -m1 'crash 요청' | python3 -c 'import json,sys; d=json.loads(sys.stdin.read()); print("PRIORITY=", d["PRIORITY"], "MESSAGE=", d["MESSAGE"].split(" ",2)[0])'
echo "## 4. '<3>' 접두사로 쓰면 systemd가 우선순위로 읽는다"
systemd-cat -t prio-demo sh -c 'echo "<3>결제 실패(접두사 있음)"; echo "ERROR 결제 실패(접두사 없음)"'
sleep 0.5
journalctl -t prio-demo -p err --no-pager -o cat
echo "## 5. logrotate: create 방식 + 파일을 열어 둔 채 쓰는 프로세스"
mkdir -p /var/log/shopapp; rm -f /var/log/shopapp/*
( exec 3>>/var/log/shopapp/app.log; for i in $(seq 1 6); do echo "line $i" >&3; sleep 0.5; done ) & W=$!
sleep 1.2
cat > /etc/logrotate.d/shopapp <<'CONF'
/var/log/shopapp/app.log {
    rotate 3
    missingok
    notifempty
    create 0640 root root
}
CONF
logrotate -f /etc/logrotate.d/shopapp; wait $W
for f in /var/log/shopapp/app.log /var/log/shopapp/app.log.1; do echo "$(basename $f): $(tr '\n' ' ' < $f 2>/dev/null)"; done
echo "## 6. copytruncate 방식"
rm -f /var/log/shopapp/*
( exec 3>>/var/log/shopapp/app.log; for i in $(seq 1 6); do echo "line $i" >&3; sleep 0.5; done ) & W=$!
sleep 1.2
sed -i 's/    create 0640 root root/    copytruncate/' /etc/logrotate.d/shopapp
logrotate -f /etc/logrotate.d/shopapp; wait $W
for f in /var/log/shopapp/app.log /var/log/shopapp/app.log.1; do echo "$(basename $f): $(tr '\n' ' ' < $f 2>/dev/null | tr -d '\0')"; done
