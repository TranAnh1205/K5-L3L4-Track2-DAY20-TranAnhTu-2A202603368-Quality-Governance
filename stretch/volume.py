from datetime import datetime
from fractions import Fraction
from math import isfinite
from statistics import mean, stdev


def _valid_amount(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) and value >= 0


def volume_check(baseline: int, observed: int, minimum: float = 0.75) -> dict:
    """Nhận số hàng nền, số quan sát cùng cửa sổ và ngưỡng tối thiểu.
    Trả {"volume_ratio": float hoặc None, "action": "WARN" hoặc "PASS"}.
    Mẫu số 0 cho tỷ lệ None. Báo lỗi với số hàng âm hoặc ngưỡng ngoài đoạn từ 0 đến 1.
    260/1.000 = 0,26, thấp hơn 0,75 nên WARN.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58.
    """
    if not all(_valid_amount(item) for item in (baseline, observed, minimum)) or minimum > 1:
        raise ValueError("Số hàng hoặc ngưỡng volume không hợp lệ")
    ratio = observed / baseline if baseline else None
    return {"volume_ratio": ratio, "action": "WARN" if ratio is not None and ratio < minimum else "PASS"}


def freshness_check(checked_at: str, latest_published_at: str, max_minutes: float = 15) -> dict:
    """Nhận thời điểm kiểm và mốc công bố mới nhất dạng ISO-8601 có múi giờ (chấp nhận hậu tố Z).
    Trả {"age_minutes": float, "action": "WARN" hoặc "PASS"}.
    WARN khi tuổi dữ liệu lớn hơn ngưỡng; đúng bằng ngưỡng vẫn PASS.
    Báo lỗi khi thiếu múi giờ, khi mốc công bố nằm sau thời điểm kiểm, hoặc ngưỡng không dương hay không hữu hạn.
    Kiểm 08:20, mốc mới nhất 08:01 cho 19 phút, lớn hơn 15 nên WARN.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58.
    """
    checked = datetime.fromisoformat(checked_at)
    published = datetime.fromisoformat(latest_published_at)
    if checked.utcoffset() is None or published.utcoffset() is None:
        raise ValueError("Thời điểm phải có múi giờ")
    age = (checked - published).total_seconds() / 60
    if age < 0 or not _valid_amount(max_minutes) or max_minutes == 0:
        raise ValueError("Tuổi dữ liệu hoặc ngưỡng freshness không hợp lệ")
    return {"age_minutes": age, "action": "WARN" if age > max_minutes else "PASS"}


def baseline_band(history: list, observed, sensitivity: float = 3, direction: str = "drop") -> dict:
    """Nhận lịch sử cùng khung giờ, giá trị quan sát, hệ số nhạy và hướng theo dõi.
    Kỳ vọng là trung bình lịch sử, độ lệch chuẩn mẫu (n−1), dải là kỳ vọng ± sensitivity·std.
    Trả {"expected", "lower", "upper", "z_score", "action"} với các số làm tròn 2 chữ số.
    direction nhận "drop", "spike" hoặc "both"; WARN khi quan sát ra ngoài dải về phía theo dõi.
    Độ lệch chuẩn 0 cho z_score None và vẫn WARN nếu quan sát khác kỳ vọng theo hướng theo dõi.
    Báo lỗi khi lịch sử dưới 2 điểm, có giá trị âm, không phải số hoặc không hữu hạn (NaN, vô cực),
    sensitivity ≤ 0 hoặc không hữu hạn, direction lạ.
    Lịch sử 940, 984, 1.020 cho dải 861,13–1.101,53; hôm nay 260 nên z ≈ −18,0 và WARN.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58.
    """
    if (len(history) < 2 or not all(_valid_amount(item) for item in history)
            or not _valid_amount(observed) or not _valid_amount(sensitivity) or sensitivity == 0
            or direction not in ("drop", "spike", "both")):
        raise ValueError("Dữ liệu nền, hướng hoặc độ nhạy không hợp lệ")
    expected = mean(history)
    deviation = stdev(history)
    lower = expected - sensitivity * deviation
    upper = expected + sensitivity * deviation
    drop = observed < lower and direction in ("drop", "both")
    spike = observed > upper and direction in ("spike", "both")
    return {"expected": round(expected, 2), "lower": round(lower, 2), "upper": round(upper, 2),
            "z_score": round((observed - expected) / deviation, 2) if deviation else None,
            "action": "WARN" if drop or spike else "PASS"}


def distribution_check(history: list, observed: dict, value: str = "paid", sensitivity: float = 3) -> dict:
    """Nhận lịch sử số hàng theo trạng thái của từng lô (kết quả GROUP BY status) và lô quan sát.
    Tính tỷ trọng của trạng thái value trong mỗi lô rồi so bằng baseline_band(direction="both").
    Trả {"share", "expected", "lower", "upper", "z_score", "action"}.
    Báo lỗi khi một lô có tổng 0, khi số hàng âm hoặc không phải số.
    Ba lô trước có paid 22 %, 23 %, 21 %; lô thứ tư còn 4 % nên WARN.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58.
    """
    def share(batch):
        if not all(_valid_amount(count) for count in batch.values()):
            raise ValueError("Số hàng theo trạng thái không hợp lệ")
        total = sum(batch.values())
        if total == 0:
            raise ValueError("Cần ít nhất một hàng để tính tỷ trọng")
        return batch.get(value, 0) / total

    observed_share = share(observed)
    return {"share": observed_share,
            **baseline_band([share(batch) for batch in history], observed_share, sensitivity, "both")}


def slo_check(good: int, total: int, target: float = 0.99) -> dict:
    """Nhận số lượt tốt, tổng số lượt và mục tiêu SLO trong khoảng (0, 1).
    Trả {"sli": float hoặc None, "budget_remaining": float hoặc None, "action": "PASS" hoặc "WARN"}.
    budget_remaining = 1 − bad/((1 − target)·total), có thể âm. Tổng 0 cho None và PASS.
    So tại đúng biên bằng Fraction. Báo lỗi khi good > total, khi số âm, khi target ngoài (0, 1).
    199/200 = 0,995 ≥ 0,99 nên PASS với budget_remaining 0,5.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58.
    """
    if (not isinstance(good, int) or not isinstance(total, int) or not 0 <= good <= total
            or not _valid_amount(target) or not 0 < target < 1):
        raise ValueError("Số lượt hoặc mục tiêu SLO không hợp lệ")
    if total == 0:
        return {"sli": None, "budget_remaining": None, "action": "PASS"}
    objective = Fraction(str(target))
    sli = Fraction(good, total)
    budget = 1 - (1 - sli) / (1 - objective)
    return {"sli": float(sli), "budget_remaining": float(budget),
            "action": "PASS" if sli >= objective else "WARN"}


if __name__ == "__main__":
    from lib.io import read_json, write_json
    from lib.paths import FIXTURES, RESULTS

    signals = read_json(FIXTURES / "s6/signals.json")
    volume = signals["volume"]
    distribution = signals["distribution"]
    write_json(RESULTS / "stretch/signals.json", {
        "volume": volume_check(volume["normal"], volume["observed"]),
        "freshness": freshness_check(**signals["freshness"]),
        "baseline_band": baseline_band(volume["history"], volume["observed"]),
        "distribution": distribution_check(distribution["history"], distribution["observed"]),
        "slo": slo_check(**signals["slo"]),
    })
