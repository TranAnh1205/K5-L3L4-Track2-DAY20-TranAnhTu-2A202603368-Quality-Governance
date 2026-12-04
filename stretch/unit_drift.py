from statistics import median


def classify_unit_change(base_props: list, candidate_props: list) -> list:
    """Nhận danh sách property ODCS của bản base và candidate.
    Đơn vị nằm trong customProperties với property == "unit" (ODCS 3.x không có trường unit cho cột).
    Trả [{"column", "from", "to", "change": "major"}] cho mỗi cột có mặt ở cả hai bản mà đơn vị khác nhau,
    sắp theo tên cột. Kiểu dữ liệu giữ nguyên vẫn là major vì ý nghĩa giá trị đổi (km → m).

    Khi bị kẹt, xem Track 5 Ngày 4, tình huống km → m.
    """
    def units(properties):
        return {column["name"]: next((item["value"] for item in column.get("customProperties", [])
                                     if item["property"] == "unit"), None)
                for column in properties}

    base, candidate = units(base_props), units(candidate_props)
    return [{"column": column, "from": base[column], "to": candidate[column], "change": "major"}
            for column in sorted(base.keys() & candidate.keys()) if base[column] != candidate[column]]


def unit_drift_check(baseline: list, observed: list, low: float = 0.5, high: float = 2.0) -> dict:
    """So trung vị quan sát với trung vị nền của cùng cột.
    Trả {"median_ratio": float làm tròn 3 chữ số hoặc None, "action": "PASS" | "BLOCK" | "NO_DATA"}.
    Danh sách rỗng hoặc trung vị nền bằng 0 cho NO_DATA. Tỷ lệ ngoài [low, high] cho BLOCK.
    """
    base = median(baseline) if baseline else 0
    if not base or not observed:
        return {"median_ratio": None, "action": "NO_DATA"}
    ratio = median(observed) / base
    return {"median_ratio": round(ratio, 3), "action": "PASS" if low <= ratio <= high else "BLOCK"}


if __name__ == "__main__":
    from lib.io import read_json, write_json
    from lib.paths import FIXTURES, RESULTS

    contracts = read_json(FIXTURES / "s9/contracts.json")
    write_json(RESULTS / "stretch/unit_drift.json", {
        "contract_changes": classify_unit_change(contracts["base"], contracts["candidate"]),
        "runtime_check": unit_drift_check(contracts["baseline_values"], contracts["observed_values"]),
    })
