# Phần mở rộng

Repo này chọn S6–S11 và S13. Cách kiểm và tính điểm ở [STRETCH](../docs/STRETCH.md).

Chạy từ thư mục gốc để tái tạo bằng chứng của các mục đã chọn.

```sh
python -m pytest tests/stretch/test_s6_s8.py tests/stretch/test_s9_s10.py tests/stretch/test_s11_s14.py -q -k "not (test_s12 or test_s14)" --junitxml=results/stretch/public-tests.xml
python -m stretch.volume
python stretch/erasure.py
python -m stretch.unit_drift
python -m stretch.escalation
python -m stretch.orchestrated_lineage
python -m stretch.quality_metrics
```

| Mã | Lệnh hoặc điểm vào | Bằng chứng |
|---|---|---|
| S1 | `uv sync --locked --extra gx`, sau đó `python -m pytest tests/stretch/test_s1_gx.py` | GX Checkpoint so với Q03–Q05 |
| S2 | `python stretch/dcc_parity.py` | `results/stretch/dcc_parity.json` và ba tệp JUnit |
| S3 | `opa test policy/`, sau đó `python -m pytest tests/stretch/test_s3_opa_parity.py` | Quyết định Rego khớp PDP Python |
| S4 | `python run.py up`, `python stretch/replay_lineage.py`, `python run.py down` | `results/stretch/marquez_jobs.json` |
| S5 | `python stretch/draft_contract.py` | Báo cáo bốn lỗi và log chi phí chế độ mock |
| S6 | `python -m stretch.volume` | `results/stretch/signals.json` ghi volume, freshness, dải nền, phân phối và SLO |
| S7 | `training_gate.check_training` | ID feature đến sau giờ dự báo và đơn trùng split |
| S8 | `python stretch/erasure.py` | Kế hoạch xoá theo tài sản dẫn xuất |
| S9 | `python -m stretch.unit_drift` | `results/stretch/unit_drift.json` ghi phân loại đổi đơn vị và tỷ lệ trung vị |
| S10 | `python -m stretch.escalation` | `results/stretch/escalation.json` ghi người quyết định, consumer cần báo và hạn phản hồi |
| S11 | `python -m stretch.orchestrated_lineage` | `results/stretch/dag_events.jsonl`, `dag_failed_events.jsonl` và `task_graph.json` |
| S12 | `training_lineage.training_run_record`, `training_event`, `log_to_mlflow` | Tag `lineage.*`, dataset input và facet `mlflow` |
| S13 | `python -m stretch.quality_metrics` | `results/stretch/quality_warn.prom` và `quality_hold.prom` |
| S14 | `retention.contract_retention_days`, `retention_plan`, `dsar_deadlines` | Kế hoạch retention và hạn DSAR |

`ol_facets.py` là helper có sẵn để kiểm facet parent và jobType theo schema đã vendor.
