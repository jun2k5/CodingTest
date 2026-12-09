#!/bin/bash
# tests/*.c를 mycc와 gcc로 각각 빌드해 실행 결과가 같은지 비교한다(차등 테스트).
set -e
ok=0
for src in tests/*.c; do
  name=$(basename "$src" .c)
  ./mycc -o "tests/$name.s" "$src"
  gcc -o "tests/$name.mycc.exe" "tests/$name.s"
  gcc -w -o "tests/$name.gcc.exe" "$src"
  a=$("./tests/$name.mycc.exe")
  b=$("./tests/$name.gcc.exe")
  if [ "$a" == "$b" ]; then
    echo "같음  $name"
    ok=$((ok + 1))
  else
    echo "다름  $name"
    diff <(echo "$a") <(echo "$b") || true
    exit 1
  fi
done
echo "C 프로그램 $ok개 일치"
