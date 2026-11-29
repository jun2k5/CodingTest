#!/bin/bash
# 03편: DNS 레코드와 조회 과정
exec 2>&1
echo "## 레코드 종류(example.com, 공개 리졸버 1.1.1.1, 값은 바뀔 수 있음)"
for t in A AAAA NS MX TXT; do
  printf '%-5s ' "$t"; dig @1.1.1.1 +short example.com $t | sort | head -3 | tr '\n' ' '; echo
done
echo "## 같은 AAAA 질의를 컨테이너 기본 리졸버로"
grep ^nameserver /etc/resolv.conf
echo "AAAA 결과 줄 수: $(dig +short example.com AAAA | wc -l)"
echo "## +trace: 루트 → com → example.com 권한 서버 순서"
dig +trace +nodnssec @1.1.1.1 example.com A 2>&1 | grep -E 'Received .* from' \
  | sed -E 's/^;; Received [0-9]+ bytes from [^(]+\(([^)]+)\).*/\1/' | awk '{print NR". "$1}'
dig +trace +nodnssec @1.1.1.1 example.com A 2>&1 | grep -E '^example\.com\.' | awk '{print $1, "TTL="$2, $4, $5}'
echo "## TTL: 캐시하는 리졸버에 2초 간격으로 두 번 조회"
dig +noall +answer example.com A | head -1 | awk '{print "1회 TTL", $2}'
sleep 2
dig +noall +answer example.com A | head -1 | awk '{print "2회 TTL", $2}'
echo "## /etc/hosts가 DNS보다 먼저(getent는 nsswitch 순서를 따른다)"
cp /etc/hosts /tmp/hosts.bak
echo "127.0.0.1 api.lab.test" >> /etc/hosts
getent hosts api.lab.test | awk '{print $1, $2}'
echo "dig 결과 줄 수: $(dig +short api.lab.test | wc -l) (dig는 hosts 파일을 보지 않는다)"
grep '^hosts:' /etc/nsswitch.conf | tr -s ' '
cat /tmp/hosts.bak > /etc/hosts
echo "## 없는 이름"
dig no-such-name.example.com | grep -E 'status:' | sed -E 's/.*(status: [A-Z]+).*/\1/'
