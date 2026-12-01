"""의존성 목록에서 직접·간접으로 들어온 취약 버전을 찾는다."""


def ver(s: str) -> tuple[int, ...]:
    return tuple(int(x) for x in s.split("."))


def find(tree: dict, name: str, fixed: str, path: tuple[str, ...] = ()) -> list[str]:
    here = path + (f"{tree['name']} {tree['version']}",)
    hit = [" > ".join(here)] if tree["name"] == name and ver(tree["version"]) < ver(fixed) else []
    for d in tree.get("deps", []):
        hit += find(d, name, fixed, here)
    return hit


if __name__ == "__main__":
    app = {"name": "app", "version": "1.0", "deps": [
        {"name": "logger", "version": "2.17.1"},
        {"name": "search-client", "version": "7.1", "deps": [{"name": "logger", "version": "2.14.1"}]},
    ]}
    print("직접 의존성만:", [d["version"] for d in app["deps"] if d["name"] == "logger"])
    print("전체 트리:", find(app, "logger", "2.17.1"))
