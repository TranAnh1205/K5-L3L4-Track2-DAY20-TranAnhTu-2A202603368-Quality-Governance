# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Trong `reconcile`, ban đầu chỉ cần `group_diffs`; phép kiểm `test_hold_keeps_previous_pointer` yêu cầu `order_diffs` nêu O-1042 (240.000 so với 480.000), nên cổng giờ gọi thêm `compare_orders` và trả `GROUP_MISMATCH` khi nhóm hoặc đơn lệch, kể cả khi tổng nhóm khớp. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Detector PII dựa trên regex theo định dạng trong POLICY.md nên bỏ sót số điện thoại hoặc CCCD viết theo định dạng khác (ví dụ chia nhóm lạ), và `classify_columns` chỉ nhìn mẫu dữ liệu. Khi đó lớp bảo vệ còn lại là nhãn hợp đồng, projection và lọc vùng. |
