#!/bin/bash
# 09편: 사용자와 파일 권한
exec 2>&1
id appuser >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin appuser
id deploy >/dev/null 2>&1 || useradd --create-home --shell /bin/bash deploy
rm -rf /srv/shop; mkdir -p /srv/shop
echo "## 1. 서비스 계정"
id appuser | sed -E 's/[0-9]+/N/g'
getent passwd appuser | cut -d: -f1,6,7
echo "## 2. 기본 umask와 새 파일 권한"
cd /srv/shop
umask; touch default.txt; mkdir default_dir; stat -c '%A %n' default.txt default_dir
(umask 077; touch private.txt; stat -c '%A %n' private.txt)
echo "## 3. 비밀 설정 파일: root 소유 644 → appuser가 읽을 수 있다"
echo "DB_PASSWORD=local-practice" > secret.env; chmod 644 secret.env
sudo -u appuser cat secret.env >/dev/null && echo "appuser 읽기: 성공"
sudo -u deploy cat secret.env >/dev/null && echo "deploy 읽기: 성공"
echo "## 4. 640 + 그룹 appuser: 앱만 읽는다"
chown root:appuser secret.env; chmod 640 secret.env; stat -c '%A %U:%G %n' secret.env
sudo -u appuser cat secret.env >/dev/null && echo "appuser 읽기: 성공"
sudo -u deploy cat secret.env 2>&1 | sed 's/^cat: /deploy 읽기: /'
echo "## 5. 디렉터리의 x 권한: 목록(r)과 통과(x)는 다르다"
mkdir -p /srv/shop/data && echo hi > /srv/shop/data/a.txt && chmod 644 /srv/shop/data/a.txt
chmod 744 /srv/shop/data
sudo -u deploy ls /srv/shop/data 2>&1 | sed 's/^/r만 있을 때 ls: /'
sudo -u deploy cat /srv/shop/data/a.txt 2>&1 | sed 's/^/r만 있을 때 cat: /'
chmod 711 /srv/shop/data
sudo -u deploy ls /srv/shop/data 2>&1 | sed 's/^/x만 있을 때 ls: /'
sudo -u deploy cat /srv/shop/data/a.txt 2>&1 | sed 's/^/x만 있을 때 cat: /'
echo "## 6. 쓰기 권한 없는 디렉터리의 파일 지우기"
chmod 755 /srv/shop/data; chmod 666 /srv/shop/data/a.txt
sudo -u deploy rm -f /srv/shop/data/a.txt 2>&1 | sed 's/^/파일이 666이어도: /'
echo "## 7. sudo 규칙: deploy는 서비스 재시작만"
echo 'deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart shopapp' > /etc/sudoers.d/deploy; chmod 440 /etc/sudoers.d/deploy
visudo -c -f /etc/sudoers.d/deploy | sed 's#/etc/sudoers.d/deploy#sudoers.d/deploy#'
sudo -u deploy sudo -n -l 2>/dev/null | grep -E 'NOPASSWD' | sed -E 's/^ +//'
sudo -u deploy sudo -n cat /etc/shadow 2>&1 | head -1
