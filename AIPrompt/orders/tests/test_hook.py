import json
import subprocess
import sys

HOOK = "scripts/block_applied_migration_edit.py"


def run(path):
    payload = json.dumps({"tool_input": {"file_path": path}})
    return subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True).returncode


def test_blocks_existing_migration():
    assert run("orders/migrations/0001_initial.py") == 2


def test_allows_other_files():
    assert run("orders/views.py") == 0
    assert run("orders/migrations/0099_new.py") == 0   # 아직 없는 새 파일
