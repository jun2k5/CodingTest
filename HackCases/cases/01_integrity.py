"""배포 파일을 실행하기 전에 서명된 목록(manifest)과 해시를 확인한다.
HMAC은 개념 설명용이다. 실제 배포에서는 공개 키 서명을 쓰고 개인 키를 CDN과 분리한다."""
import hashlib
import hmac
import json


def make_manifest(files: dict[str, bytes], key: bytes) -> dict:
    hashes = {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())}
    body = json.dumps(hashes, sort_keys=True).encode()
    return {"hashes": hashes, "sig": hmac.new(key, body, hashlib.sha256).hexdigest()}


def verify(files: dict[str, bytes], manifest: dict, key: bytes) -> list[str]:
    body = json.dumps(manifest["hashes"], sort_keys=True).encode()
    sig = hmac.new(key, body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, manifest["sig"]):
        return ["목록 서명 불일치"]
    bad = []
    for name in sorted(set(files) | set(manifest["hashes"])):
        if name not in files:
            bad.append(f"{name}: 파일 없음")
        elif name not in manifest["hashes"]:
            bad.append(f"{name}: 목록에 없음")
        elif hashlib.sha256(files[name]).hexdigest() != manifest["hashes"][name]:
            bad.append(f"{name}: 해시 불일치")
    return bad


if __name__ == "__main__":
    key = b"local-test-key"
    files = {"notice.js": b"show(1)", "banner.js": b"draw(1)"}
    m = make_manifest(files, key)
    print("원본:", verify(files, m, key) or "통과")
    changed = files | {"notice.js": b"show(2)"}
    print("파일만 변조:", verify(changed, m, key))
    forged = make_manifest(changed, b"attacker-key")
    print("목록까지 변조:", verify(changed, forged, key))
