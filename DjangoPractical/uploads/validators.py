"""업로드 검증 규칙(16편).

클라이언트가 보낸 파일 이름·Content-Type·크기는 믿지 않는다. 요청 단계에서 한 번,
업로드가 끝난 뒤 저장소에 실제로 올라간 파일로 한 번 더 확인한다.
"""
from pathlib import PurePosixPath

ALLOWED = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".pdf": "application/pdf",
}
MAGIC = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "application/pdf": b"%PDF-",
}


def check_declared(filename: str, content_type: str, size: int, max_bytes: int) -> list[str]:
    errors = []
    ext = PurePosixPath(filename.lower()).suffix
    if ext not in ALLOWED:
        errors.append(f"허용하지 않는 확장자다: {ext or '(없음)'}")
    elif ALLOWED[ext] != content_type:
        errors.append(f"확장자 {ext}와 Content-Type {content_type}이 맞지 않는다")
    if not 0 < size <= max_bytes:
        errors.append(f"크기는 1~{max_bytes}바이트다")
    if "/" in filename or "\\" in filename:
        errors.append("파일 이름에 경로 구분자를 쓸 수 없다")
    return errors


def check_magic(content_type: str, head: bytes) -> bool:
    return head.startswith(MAGIC[content_type])
