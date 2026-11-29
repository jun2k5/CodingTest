#!/bin/bash
# 05편: 캐시 헤더와 조건부 요청
exec 2>&1
bash /lab/web_setup.sh
U=http://lab.test:8080
h() { grep -iE "^(HTTP|$1)" | tr -d '\r' | sed -E 's/"[0-9a-f]+-[0-9a-f]+"/"(ETag값)"/; s/(Last-Modified|Expires): .*/\1: (날짜)/'; }
echo "## 1. 정적 CSS: 검증용 ETag·Last-Modified + max-age"
curl -sI $U/static/app.css | h 'etag|last-modified|cache-control|expires'
ETAG=$(curl -sI $U/static/app.css | tr -d '\r' | awk -F': ' 'tolower($1)=="etag"{print $2}')
echo "# 실행마다 다름: ETag 원값과 파일 수정 시각(초)·크기의 16진수"
echo "ETag=$ETAG"
printf 'mtime=%x size=%x
' $(stat -c '%Y %s' /srv/www/static/app.css)
echo "## 2. 같은 ETag로 조건부 요청(If-None-Match)"
curl -s -o /dev/null -w '상태=%{http_code} 본문=%{size_download}바이트\n' -H "If-None-Match: $ETAG" $U/static/app.css
echo "## 3. 같은 초 안에, 같은 길이로 내용만 바꾼 뒤 같은 ETag로 다시"
echo 'body { color: #000; }' > /srv/www/static/app.css
curl -s -o /dev/null -w '상태=%{http_code} 본문=%{size_download}바이트
' -H "If-None-Match: $ETAG" $U/static/app.css
echo "## 4. 1초 뒤 다시 바꾼 다음 같은 ETag로"
sleep 1.1
echo 'body { color: #111; }' > /srv/www/static/app.css
curl -s -o /dev/null -w '상태=%{http_code} 본문=%{size_download}바이트
' -H "If-None-Match: $ETAG" $U/static/app.css
echo "## 5. If-Modified-Since: 먼 미래 날짜 / Last-Modified와 같은 값"
curl -s -o /dev/null -w '미래 날짜=%{http_code}
' -H "If-Modified-Since: Fri, 01 Jan 2100 00:00:00 GMT" $U/index.html
LM=$(curl -sI $U/index.html | tr -d '
' | awk -F': ' 'tolower($1)=="last-modified"{print $2}')
curl -s -o /dev/null -w '같은 값=%{http_code}
' -H "If-Modified-Since: $LM" $U/index.html
echo "## 6. API: no-store"
curl -sI $U/api/items | h 'cache-control|etag'
echo 'body { color: #333; }' > /srv/www/static/app.css
