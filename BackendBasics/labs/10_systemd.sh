#!/bin/bash
# 10편: systemd로 앱 운영
exec 2>&1
pkill -f shopapp.py; sleep 0.3
mkdir -p /opt/shopapp && cp /lab/shopapp.py /opt/shopapp/
[ -f /srv/shop/secret.env ] || { mkdir -p /srv/shop; echo "DB_PASSWORD=local-practice" > /srv/shop/secret.env; }
chown root:appuser /srv/shop/secret.env; chmod 640 /srv/shop/secret.env
cp /lab/shopapp.service /etc/systemd/system/shopapp.service
systemctl daemon-reload
systemctl reset-failed shopapp 2>/dev/null
journalctl --rotate >/dev/null 2>&1; journalctl --vacuum-time=1s >/dev/null 2>&1
echo "## 1. 시작과 상태"
systemctl enable --now shopapp 2>&1 | sed -E 's/^Created symlink .*/(enable: multi-user.target.wants에 링크 생성)/'
sleep 1
systemctl is-active shopapp; systemctl is-enabled shopapp
systemctl show shopapp -p User -p Restart -p NRestarts -p ActiveState | sort
curl -s http://127.0.0.1:8000/ | sed -E 's/"pid": [0-9]+/"pid": N/'; echo
echo "## 2. 프로세스를 강제로 죽이면(SIGKILL) → Restart=on-failure"
OLD=$(systemctl show shopapp -p MainPID --value)
kill -9 $OLD; sleep 2
NEW=$(systemctl show shopapp -p MainPID --value)
echo "MainPID 바뀜? $([ "$OLD" != "$NEW" ] && echo 예 || echo 아니오)"; systemctl show shopapp -p NRestarts
echo "## 3. 앱이 종료 코드 3으로 죽으면"
curl -s -o /dev/null http://127.0.0.1:8000/crash; sleep 2
systemctl show shopapp -p NRestarts -p ActiveState | sort
echo "## 4. systemctl stop: SIGTERM으로 정상 종료 → 재시작 안 함"
systemctl stop shopapp; systemctl show shopapp -p ActiveState -p Result | sort
echo "## 5. 보호 옵션 확인: 앱 사용자로 쓰기 시도"
systemctl start shopapp; sleep 1
PID=$(systemctl show shopapp -p MainPID --value)
echo "서비스 프로세스의 마운트 네임스페이스에서:"
nsenter -t $PID -m setpriv --reuid=appuser --regid=appuser --init-groups touch /srv/shop/x 2>&1 | sed 's/^touch: /  /'
nsenter -t $PID -m setpriv --reuid=appuser --regid=appuser --init-groups sh -c 'touch /tmp/y && echo "  /tmp 쓰기: 성공(PrivateTmp, 호스트 /tmp와 분리)"'
echo "같은 명령을 서비스 밖(호스트 네임스페이스)에서:"
setpriv --reuid=appuser --regid=appuser --init-groups touch /srv/shop/x 2>&1 | sed 's/^touch: /  /'
echo "## 6. journal에 남은 앱 로그"
journalctl -u shopapp --no-pager -o cat | grep -vE '^$' | sed -E 's/pid=[0-9]+/pid=N/; s/request "GET ([^ ]+) HTTP\/1.1" ([0-9]+).*/request GET \1 \2/' | tail -12
