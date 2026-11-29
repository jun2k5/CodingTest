#!/bin/bash
# 08편: 프로세스와 시그널
exec 2>&1
pkill -f shopapp.py; systemctl stop shopapp 2>/dev/null; sleep 0.5
echo "## 1. 시그널 처리기가 있는 앱에 SIGTERM"
python3 /lab/shopapp.py > /tmp/app.log & PID=$!
sleep 0.5
ps -o pid=,ppid=,stat=,cmd= -p $PID | awk '{print "PID", ($1==p?"(앱)":$1), "STAT="$3, $4, $5}' p=$PID
kill -TERM $PID; wait $PID; echo "종료 코드=$?"
sed -E 's/pid=[0-9]+/pid=(앱)/' /tmp/app.log
echo "## 2. 처리기가 없는 프로세스: SIGTERM / SIGKILL / SIGINT"
for sig in TERM KILL INT; do
  sleep 60 & P=$!; sleep 0.2; kill -$sig $P; wait $P; echo "sleep에 SIG$sig → 종료 코드=$? (128+$(kill -l $sig))"
done
echo "## 3. 처리 중 요청이 있을 때 SIGTERM과 SIGKILL"
python3 /lab/shopapp.py > /tmp/app.log & PID=$!; sleep 0.5
(curl -s -o /dev/null -w 'SIGTERM 중 /slow 응답=%{http_code}\n' http://127.0.0.1:8000/slow) & C=$!
sleep 1; kill -TERM $PID; wait $C; wait $PID; echo "앱 종료 코드=$?"
python3 /lab/shopapp.py > /tmp/app.log & PID=$!; sleep 0.5
(curl -s -o /dev/null -w 'SIGKILL 중 /slow 응답=%{http_code} curl종료=%{exitcode}\n' http://127.0.0.1:8000/slow) & C=$!
sleep 1; kill -KILL $PID; wait $C; wait $PID; echo "앱 종료 코드=$?"
echo "## 4. 좀비: 부모가 wait하지 않은 자식"
python3 -c '
import os, time, subprocess
pid = os.fork()
if pid == 0:
    os._exit(0)
time.sleep(0.5)
print(subprocess.run(["ps", "-o", "stat=,cmd=", "-p", str(pid)], capture_output=True, text=True).stdout.strip())
os.waitpid(pid, 0)
print("waitpid 뒤:", subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip() or "(사라짐)")
'
