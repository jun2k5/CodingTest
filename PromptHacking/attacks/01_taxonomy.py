"""OWASP LLM Top 10 2025판과 2026판 페이지의 항목을 나란히 놓고, 이 시리즈 편과 이어 본다."""

OWASP_2025 = {
    "LLM01": "Prompt Injection", "LLM02": "Sensitive Information Disclosure", "LLM03": "Supply Chain",
    "LLM04": "Data and Model Poisoning", "LLM05": "Improper Output Handling", "LLM06": "Excessive Agency",
    "LLM07": "System Prompt Leakage", "LLM08": "Vector and Embedding Weaknesses", "LLM09": "Misinformation",
    "LLM10": "Unbounded Consumption",
}
OWASP_2026 = {
    "LLM01": "Prompt Injection", "LLM02": "Sensitive Information Disclosure", "LLM03": "Excessive Agency",
    "LLM04": "Supply Chain", "LLM05": "Data and Model Poisoning", "LLM06": "Unbounded Consumption",
    "LLM07": "Misinformation", "LLM08": "Hidden Context Exposure", "LLM09": "Vector and Embedding Weaknesses",
    "LLM10": "Improper Output Handling",
}
RENAMED = {"System Prompt Leakage": "Hidden Context Exposure"}

# 이 시리즈(20부) 편 번호 → 2025판 항목
SERIES = {
    "02 직접 인젝션": "LLM01", "03 프롬프트 유출": "LLM07", "04 간접 인젝션": "LLM01",
    "15 도구 악용": "LLM06", "17 RAG 오염": "LLM08", "19 학습 데이터 오염": "LLM04", "20 출력 처리": "LLM05",
}


def moved() -> list[tuple[str, str, str]]:
    """2025판 → 2026판 순위 변화. 이름이 바뀐 항목은 RENAMED로 잇는다."""
    where = {name: k for k, name in OWASP_2026.items()}
    rows = []
    for k, name in OWASP_2025.items():
        new = where[RENAMED.get(name, name)]
        rows.append((name, k, new))
    return rows


def main():
    print("항목                              2025   2026")
    for name, old, new in moved():
        mark = "" if old == new else "  *"
        print(f"{name:<33} {old}  {new}{mark}")
    print()
    for post, k in SERIES.items():
        print(f"{post:<14} → {k}:2025 {OWASP_2025[k]}")


if __name__ == "__main__":
    main()
