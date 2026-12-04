from lib.types import BatchAction, RuleResult, RuleSpec

_ORDER = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}


def summarize_rule(rule: RuleSpec, eligible_count: int, bad_ids: list[str]) -> RuleResult:
    """Tổng hợp kết quả một rule từ mẫu số và danh sách ID lỗi."""
    bad = sorted(set(bad_ids))
    if len(bad) > eligible_count:
        raise ValueError("Số ID lỗi phân biệt vượt mẫu số")
    if eligible_count == 0:
        action = "WARN" if rule.severity == "WARN" else "HOLD"
        return RuleResult(rule.rule_id, 0, bad, None, "NO_DATA", rule.severity, action)
    good = eligible_count - len(bad)
    passed = good * 100 >= rule.threshold * eligible_count
    return RuleResult(rule.rule_id, eligible_count, bad, good / eligible_count,
                      "PASS" if passed else "FAIL", rule.severity,
                      "PASS" if passed else rule.action)


def decide_action(results: list[RuleResult]) -> BatchAction:
    """Chọn action nặng nhất: PASS < WARN < QUARANTINE < HOLD."""
    return max((r.action for r in results), key=_ORDER.__getitem__, default="PASS")
