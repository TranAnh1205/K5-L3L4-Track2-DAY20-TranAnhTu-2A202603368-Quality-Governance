# Báo cáo công bố orders

## R1 · Chất lượng và đối soát

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Ở lượt tích hợp, Q01 sai 32/4.054 khóa phiên bản đơn và Q02 sai 8/2.000 đơn tại cutoff (cùng `HOLD`), Q03 sai 9/4.252 và Q04 sai 27/4.252 lượt nhận (cùng `QUARANTINE`), còn Q05 phát hiện 162/4.090 khóa trùng (`WARN`). Q06 có 60/4.252 lượt sai cửa sổ thời gian, vẫn `PASS` ở mức 98,6% so với ngưỡng 95%, và `late_receipt_notice` ghi `WARN` riêng. Cấu hình Q05 và Q06 dùng `WARN` khi trượt ngưỡng, nên nếu đổi action của Q05 thành `HOLD`, vi phạm uniqueness sẽ đủ để chặn lượt công bố đầu ngay cả khi các replay đã được gộp tại Silver. Gold đối soát theo `(cutoff_utc, order_date_utc, region, currency)` vì sai lệch giữa các nhóm có thể bù nhau trong tổng lô. Trong fixture O-1042, việc cộng hai lượt nhận cùng offset làm ứng viên ghi 480.000 VND thay vì 240.000 VND ở Silver, khiến nhóm NORTH/VND lệch từ 2 hàng và 460.000 VND lên 3 hàng và 700.000 VND, nên cổng trả `HOLD / GROUP_MISMATCH` và giữ `gold-prev`. Ca O-1042 công bố 2 hàng sau dedup, còn lượt phục hồi của bộ tích hợp sau khi loại lỗi chặn và đối soát công bố 1.630 hàng, 358.429.000 VND trên 42 nhóm.

## R2 · Nguồn đối chứng

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Lần nhận `orders:0:816` (dòng 817, O-00141, `source_seq` 2) ghi 261.500 VND, chênh 500 VND với dòng 291 của sổ cái, nên Q01 báo `ACCURACY_MISMATCH`. Q04 cho qua vì số tiền là số nguyên không âm và `paid` thuộc miền trạng thái. Trong hệ thống thật, tôi sẽ dùng sổ cái thanh toán độc lập với luồng `orders` và ghép theo `(order_id, source_seq)` để biết số tiền hợp lệ về hình thức có khớp khoản thanh toán hay không.

## R3 · Hợp đồng và RACI

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`, `results/stretch/escalation.json`.

JUnit ghi `BREAKING_REQUIRES_MAJOR` cho `minor_rename` vì xóa `status` và thêm cột bắt buộc `order_status` đều phá tương thích. Ca `major_unapproved` bị `MISSING_CONSUMER_APPROVAL` vì registry ở base thiếu phê duyệt gắn với version và SHA-256 của candidate từ `revenue_dashboard`, `cancel_training_set` và `orders_agent`. Ca `major_approved` đạt `MIGRATION_VERIFIED` sau khi đủ phê duyệt và fixture đạt `PASS`. Tôi đề xuất nâng từ `1.4.0` lên `2.0.0`, giữ hai cột song song 30 ngày để consumer kiểm chứng qua một kỳ đối soát rồi để `orders_owner` duyệt gỡ cột cũ sau khi cả ba consumer xác nhận. RACI theo ownership gồm `orders_owner` (A), `orders_steward` và `platform_custodian` (R), `privacy_officer` (C). Trong S10, ca `INC-20` cho thấy charter dùng mức sự cố để chọn `orders_owner` quyết định và đặt hạn 07:40 UTC, rồi dùng cột ảnh hưởng `ship_distance` để chỉ báo `cancel_training_set`.

## R4 · Lineage và độ phủ

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`, `results/stretch/dag_failed_events.jsonl`, `results/stretch/task_graph.json`.

Ở ca deck, `normalize_orders` có run ID `7924f02e-8cad-5692-bb04-7b3993fccb16`. Đường cột kỳ vọng đi từ `source.orders/status` qua `bronze.order_events/after.status` và `silver.orders/status` tới `serving.orders_agent/order_status`. Coverage 2/3 cho `POSSIBLE_IMPACT` từ nguồn và `CONFIRMED_IMPACT` từ Bronze vì hai cạnh cuối đã có sự kiện `COMPLETE` hợp lệ. Ca full bổ sung cặp `START` và `COMPLETE` cùng run của `ingest_orders`, với facet column lineage của `after.status` trên `COMPLETE`, nên đạt 3/3 và xác nhận tác động từ nguồn tới view. Trong fixture S11, đồ thị bàn giao có 3 cạnh khi DAG thành công và chỉ còn cạnh `ingest_orders` → `normalize_orders` khi `publish_gold` phát `FAIL`, vì phép dựng đồ thị chỉ dùng task đã `COMPLETE`.

## R5 · Quyền đọc và lưu giữ

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` được `ALLOW_REGION` và thực hiện 1 truy vấn, trả O-1042 ở NORTH với email đã che và số điện thoại trong ghi chú được thay bằng `[PHONE]`. `req-03` bị `REGION_DENIED`, trả 0 hàng và thực hiện 0 truy vấn vì agent có vùng NORTH trong registry nhưng yêu cầu SOUTH. Detector đạt 78 TP, 0 FP và 0 FN trên fixture công khai (`errors` rỗng), song dữ liệu tự do như số điện thoại viết bằng chữ vẫn có thể lọt qua lớp che ghi chú. Nhãn `restricted` trong `contracts/customers.odcs.yaml` xác định cột cần kiểm soát kể cả khi detector bỏ sót, còn gateway thực thi giới hạn vùng và view chỉ trả các cột đã chọn, bỏ họ tên, điện thoại và số định danh gốc, đồng thời che email. Theo Điều 2 khoản 1 và 11 của Luật 91/2025/QH15 và Điều 3 khoản 1, 7 và 11 của Nghị định 356/2025/NĐ-CP, cần bảo vệ cả họ tên, điện thoại, số định danh lẫn email và `customer_id` khi chúng giúp nhận diện cá nhân, và email đã che cùng mã đơn vẫn có thể hỗ trợ liên kết lại. Tôi đề xuất giữ quarantine tối đa 30 ngày phục vụ đối soát và phát lại, xóa sớm khi hoàn thành mục đích theo nguyên tắc tại Điều 3 khoản 3 và Điều 14 của Luật 91, đồng thời hỏi Pháp chế khi có yêu cầu giữ lâu hơn và ghi lại lý do cùng người phê duyệt. [Luật 91/2025/QH15](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf) · [Nghị định 356/2025/NĐ-CP](https://vanban.chinhphu.vn/default.aspx?docid=216387&pageid=27160)
