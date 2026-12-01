"""배포 압축본과 저장소 태그의 파일 목록·내용을 비교한다."""


def diff(repo: dict[str, bytes], tarball: dict[str, bytes], generated: set[str]) -> dict[str, list[str]]:
    return {
        "압축본에만 있음": sorted(set(tarball) - set(repo) - generated),
        "생성 파일(따로 검토)": sorted(set(tarball) & generated),
        "내용 다름": sorted(n for n in set(repo) & set(tarball) if repo[n] != tarball[n]),
    }


if __name__ == "__main__":
    repo = {"src/lib.c": b"a", "README": b"r", "tests/data.bin": b"t"}
    tar = repo | {"configure": b"gen", "m4/build-helper.m4": b"new"}
    for k, v in diff(repo, tar, {"configure"}).items():
        print(f"{k}: {v}")
