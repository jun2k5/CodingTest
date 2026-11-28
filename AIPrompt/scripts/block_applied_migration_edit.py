"""PreToolUse 훅: 이미 있는 마이그레이션 파일을 고치려 하면 막는다(종료 코드 2).

새 마이그레이션은 makemigrations로 만들게 하고, 기존 파일 편집만 차단한다.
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
