#!/bin/bash
# 02편: TCP 연결 수립·종료를 tcpdump와 ss로 본다
exec 2>&1
sleep 61  # 앞선 실행의 TIME-WAIT(60초)이 사라지길 기다린다
python3 /lab/tcp_echo.py & SRV=$!
sleep 0.5
echo "## 서버 대기 상태"
ss -tan 'sport = :9000' | awk 'NR==1 || /LISTEN/ {print $1, $4}'
tcpdump -i lo -nn -l -c 14 'tcp port 9000 or tcp port 9001' 2>/dev/null > /tmp/dump.txt & DUMP=$!
sleep 0.5
echo "## 클라이언트 1: 연결하고 1초 유지"
python3 /lab/tcp_client.py 9000 1 &
sleep 0.5
echo "## 응답 직후 상태(서버가 먼저 close, 클라이언트는 아직 열어 둠)"
ss -tan '( sport = :9000 or dport = :9000 )' | awk '!/LISTEN/ && NR>1 {print $1, $4, "->", $5}' | sed -E 's/:[0-9]{5}/:(임시포트)/g'
sleep 1
echo "## 양쪽 모두 닫은 뒤 상태"
ss -tan '( sport = :9000 or dport = :9000 )' | awk '!/LISTEN/ && NR>1 {print $1, $4, "->", $5}' | sed -E 's/:[0-9]{5}/:(임시포트)/g'
echo "## 클라이언트 2: 아무도 듣지 않는 포트 9001"
python3 /lab/tcp_client.py 9001
python3 /lab/tcp_client.py 9000 >/dev/null
sleep 1; kill $DUMP 2>/dev/null; wait $SRV 2>/dev/null
echo "## tcpdump: 플래그만(S=SYN, .=ACK, P=PUSH, F=FIN, R=RST)"
sed -E 's/^[0-9:.]+ IP //; s/\.[0-9]{5}/.(임시포트)/g; s/, seq.*//; s/, ack.*//; s/, win.*//' /tmp/dump.txt
