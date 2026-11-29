#!/bin/bash
exec 2>&1
echo "# 실행마다 다름"
for i in 1 2 3; do
curl -s -o /dev/null -w 'dns=%{time_namelookup}s tcp=%{time_connect}s tls=%{time_appconnect}s first_byte=%{time_starttransfer}s total=%{time_total}s\n' https://example.com/
done
