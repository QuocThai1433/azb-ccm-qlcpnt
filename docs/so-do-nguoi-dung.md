# CCM làm được gì cho anh chị? (sơ đồ cho người dùng)

Ngày lập: 23/11/2026.

**Bản chính để team cùng sửa (23/11/2026):** https://claude.ai/artifact/WE8kMYU2hcXQKouq33oe5v. Đây là tài liệu dùng chung, mọi người sửa trực tiếp, comment và điền câu trả lời vào bảng câu hỏi. Khi team chốt, cập nhật lại file này và `lo-trinh.md` theo bản chung.

> Biết trước sẽ tiêu bao nhiêu – biết ngay đang tiêu bao nhiêu – cảnh báo sớm khi sắp lỗ.

```mermaid
flowchart TD
  A["📄 B0. Nhận hợp đồng<br/>Phòng dự thầu chuyển hồ sơ trúng thầu"]
  B["💰 B1. Đặt ngân sách tổng<br/>Công trình được tiêu bao nhiêu, lãi bao nhiêu"]
  C["🗓️ B2. Chia ngân sách theo tháng, hạng mục<br/>Tháng nào mua gì, thuê ai, bao nhiêu tiền"]
  D["🧾 B3. Ghi lại chi tiêu thật<br/>Hoá đơn, vật tư nhập, công nhân, thầu phụ"]
  E{"📊 B4. Tiêu đúng kế hoạch không?"}
  F["✅ Ổn: tiếp tục tháng sau"]
  G["⚠️ B6. Lệch ít<br/>Dời lịch, chia lại tiền giữa các tháng/hạng mục"]
  H["🚨 B5. Lệch nhiều / phát sinh<br/>Xin Giám đốc duyệt tăng/giảm ngân sách"]
  I["🏁 B7. Kết thúc & quyết toán<br/>Biết chính xác lãi/lỗ của công trình"]
  A --> B --> C --> D --> E
  E -->|Đúng| F --> D
  E -->|Lệch ít| G --> C
  E -->|Lệch nhiều| H --> B
  E -->|Xong công trình| I
```

## Mỗi người dùng phần mềm để làm gì
| Ai | Dùng ở bước | Được gì |
|---|---|---|
| Phòng dự thầu | B0 | Bàn giao hồ sơ một lần, không gửi file qua lại |
| QS / Kế hoạch | B1, B2, B4, B5 | Lập ngân sách, xem lệch ở đâu, đề xuất điều chỉnh |
| Chỉ huy trưởng | B2, B3, B6 | Biết tháng này được tiêu bao nhiêu, chủ động dời lịch |
| Kế toán, Mua hàng | B3, B7 | Nhập chi phí một chỗ, quyết toán nhanh |
| Ban Giám đốc | B1, B5, B7 | Duyệt ngân sách, nhận cảnh báo sớm, xem lãi/lỗ |
