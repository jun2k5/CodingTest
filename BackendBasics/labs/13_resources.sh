#!/bin/bash
# 13편: 메모리, 디스크, 파일 디스크립터
exec 2>&1
echo "# 실행마다 다름: 컨테이너가 보는 메모리와 디스크"
free -m | awk 'NR==1{print "      ", $1, $2, $6} NR==2{print $1, $2, $3, $7}'
df -h / | awk '{print $1, $2, $3, $4, $5}'
echo "## 1. 디스크가 꽉 차면(5MB tmpfs)"
umount /mnt/small 2>/dev/null; mkdir -p /mnt/small; mount -t tmpfs -o size=5m tmpfs /mnt/small
dd if=/dev/zero of=/mnt/small/big bs=1M count=10 2>&1 | grep -E 'No space|copied' | sed -E 's/, [0-9.]+ s, .*//'
df -h /mnt/small | awk 'NR==2{print "사용률", $5}'
echo "## 2. 지웠는데 공간이 안 돌아온다: 열려 있는 파일"
rm -f /mnt/small/big
dd if=/dev/zero of=/mnt/small/app.log bs=1M count=4 2>/dev/null
( exec 3</mnt/small/app.log; sleep 5 ) & HOLD=$!
sleep 0.3; rm /mnt/small/app.log
echo "rm 뒤 ls: $(ls /mnt/small | wc -l)개 파일, 사용률 $(df -h /mnt/small | awk 'NR==2{print $5}')"
ls -l /proc/$HOLD/fd 2>/dev/null | grep -o '/mnt/small/app.log (deleted)'
kill $HOLD; wait $HOLD 2>/dev/null
echo "프로세스 종료 뒤 사용률 $(df -h /mnt/small | awk 'NR==2{print $5}')"
echo "## 3. 파일 디스크립터 한도"
echo "soft=$(ulimit -Sn) hard=$(ulimit -Hn)"
python3 - <<'PY'
import resource
resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
files = []
try:
    while True:
        files.append(open("/etc/hostname"))
except OSError as e:
    print(f"열린 파일 {len(files)}개에서: {e.strerror} (errno {e.errno})")
PY
echo "## 4. systemd 서비스의 한도(같은 컨테이너)"
systemctl show shopapp -p LimitNOFILE -p LimitNOFILESoft
umount /mnt/small
