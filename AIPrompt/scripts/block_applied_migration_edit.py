"""PreToolUse 훅(matcher: Edit|Write): 이미 있는 마이그레이션 파일을 고치려 하면 막는다(종료 코드 2).

새 마이그레이션은 makemigrations로 만들게 하고, 기존 파일 편집만 차단한다.
- 적용 여부가 아니라 "파일이 있는지"를 본다(이름은 적용된 파일을 막으려는 의도에서 붙였다).
- Bash 명령(sed -i 등)이나 다른 프로세스가 파일을 바꾸는 것은 Edit|Write 훅에 잡히지 않는다.
  흔한 실수를 줄이는 장치이고, 최종 확인은 git diff와 makemigrations --check로 한다.
"""
import json
import pathlib
import re
import sys

sys.stderr.reconfigure(encoding="utf-8")
data = json.load(sys.stdin)
path = data.get("tool_input", {}).get("file_path", "")
if re.search(r"[\/]migrations[\/]\d{4}_.+\.py$", path) and pathlib.Path(path).exists():
    print(f"이미 있는 마이그레이션은 고치지 않는다: {path}. 새 마이그레이션을 makemigrations로 만든다.",
          file=sys.stderr)
    sys.exit(2)
sys.exit(0)
