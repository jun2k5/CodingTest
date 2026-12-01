"""웹 루트의 파일을 배포 목록과 비교해 새로 생기거나 바뀐 파일을 찾는다."""
import hashlib
import pathlib
import tempfile


def snapshot(root: pathlib.Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def compare(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    return {"추가": sorted(set(after) - set(before)), "삭제": sorted(set(before) - set(after)),
            "변경": sorted(k for k in set(before) & set(after) if before[k] != after[k])}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        (root / "index.html").write_text("v1")
        base = snapshot(root)
        (root / "unknown.txt").write_text("?")
        (root / "index.html").write_text("v2")
        for k, v in compare(base, snapshot(root)).items():
            print(f"{k}: {v}")
