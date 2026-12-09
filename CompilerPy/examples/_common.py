"""예제들이 함께 쓰는 도우미."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    return (ROOT / "programs" / f"{name}.mini").read_text(encoding="utf-8")


def title(text):
    print(f"--- {text} ---")
