"""S13: xuất kết quả chất lượng thành metric Prometheus (Track 5 / Module 6: Prometheus + Grafana).

Job batch không sống đủ lâu để Prometheus scrape, nên mẫu chuẩn là đẩy lên Pushgateway
rồi Prometheus scrape Pushgateway với honor_labels: true. Bài này viết định dạng text exposition
bằng tay để hiểu nó; khi làm thật có thể dùng prometheus-client (CollectorRegistry + push_to_gateway).
"""

from math import isfinite

from lib.clock import parse_utc

ACTION_LEVEL = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}


def render_metrics(rules: list, batch_action: str, finished_at: str) -> str:
    """Nhận kết quả luật [{"rule_id", "dimension", "pass_rate" (0–100 hoặc None), "eligible_count"}],
    hành động của batch (PASS/WARN/QUARANTINE/HOLD) và mốc kết thúc UTC "...Z".
    Trả văn bản text exposition 0.0.4, mỗi họ metric có dòng # HELP và # TYPE gauge:
    - n20_quality_rule_pass_ratio{dimension,rule_id}: pass_rate / 100, làm tròn 4 chữ số.
      Luật có pass_rate None (không có hàng đủ điều kiện) thì bỏ qua, không phát NaN.
    - n20_quality_rule_eligible_rows{dimension,rule_id}: eligible_count (mọi luật).
    - n20_quality_batch_action_level: theo ACTION_LEVEL.
    - n20_quality_last_success_timestamp_seconds: epoch giây của finished_at, chỉ khi batch PASS hoặc WARN.
    Nhãn sắp theo tên; giá trị nhãn thoát \\ thành \\\\, " thành \\" và xuống dòng thành \\n.
    Mẫu trong cùng họ sắp theo rule_id. Văn bản kết thúc bằng một ký tự xuống dòng.
    """
    def escape(value):
        return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")

    def labels(rule):
        return f'{{dimension="{escape(rule["dimension"])}",rule_id="{escape(rule["rule_id"])}"}}'

    def add_family(lines, name, description, samples):
        lines.extend((f"# HELP {name} {description}", f"# TYPE {name} gauge"))
        lines.extend(f"{name}{label} {value}" for label, value in samples)

    ordered = sorted(rules, key=lambda rule: rule["rule_id"])
    ratios = [(labels(rule), round(rule["pass_rate"] / 100, 4)) for rule in ordered
              if rule["pass_rate"] is not None and isfinite(rule["pass_rate"])]
    eligible = [(labels(rule), rule["eligible_count"]) for rule in ordered]
    lines = []
    add_family(lines, "n20_quality_rule_pass_ratio", "Fraction of eligible rows passing the rule.", ratios)
    add_family(lines, "n20_quality_rule_eligible_rows", "Number of rows eligible for the rule.", eligible)
    add_family(lines, "n20_quality_batch_action_level", "Severity of the batch quality action.",
               [("", ACTION_LEVEL[batch_action])])
    if batch_action in ("PASS", "WARN"):
        add_family(lines, "n20_quality_last_success_timestamp_seconds", "Unix time of the last successful batch.",
                   [("", parse_utc(finished_at).timestamp())])
    return "\n".join(lines) + "\n"


def push_metrics(text: str, gateway_url: str, job: str = "n20_quality") -> int:
    """Tùy chọn, cần Pushgateway (compose profile obs). Gửi PUT {gateway_url}/metrics/job/{job}
    với Content-Type "text/plain; version=0.0.4". Trả mã HTTP. Chỉ chạy với địa chỉ 127.0.0.1.
    """
    raise NotImplementedError("TODO S13: push_metrics")


if __name__ == "__main__":
    from lib.io import read_json, write_text
    from lib.paths import FIXTURES, RESULTS

    quality = read_json(FIXTURES / "s13/quality.json")
    out = RESULTS / "stretch"
    for action in ("WARN", "HOLD"):
        text = render_metrics(quality["rules"], action, quality["finished_at"])
        write_text(out / f"quality_{action.lower()}.prom", text)
