"""네트워크 분리 전후로 한 대가 감염됐을 때 닿는 서버 수를 센다."""


def reachable(start: str, links: dict[str, set[str]]) -> set[str]:
    seen, todo = {start}, [start]
    while todo:
        for n in links.get(todo.pop(), set()) - seen:
            seen.add(n)
            todo.append(n)
    return seen - {start}


if __name__ == "__main__":
    hosts = [f"pc{i}" for i in range(1, 7)] + ["file", "backup"]
    flat = {h: set(hosts) - {h} for h in hosts}
    split = {h: {"file"} for h in hosts if h.startswith("pc")}
    print("평평한 망:", len(reachable("pc1", flat)), "백업 포함:", "backup" in reachable("pc1", flat))
    print("나눈 망:", len(reachable("pc1", split)), "백업 포함:", "backup" in reachable("pc1", split))
