# Spec 024 – Định mức nội bộ AZB (nạp từ Excel master, chỉ tra cứu)

Ngày 04/12/2026. Lão đại yêu cầu nạp file `AZB_DINHMUC_MASTER_STRUCTURE_v4_20.10.2026.xlsx` vào CCM và chọn: **bộ lõi định mức**, **bảng mới + lệnh CLI + màn xem** (hỏi đáp 04/12/2026). Spec ngắn vì là dữ liệu tra cứu, không đổi nghiệp vụ B0–B7.

## Phạm vi
- Nạp 7 trang: 02 bộ môn (34), 03 WBS (72), 04 loại công tác (21), 05 mã định mức (735: 321 `OK`, 414 `LUMP_SUM`), 06 tài nguyên (782: 585 VT, 176 NC, 21 MTC), 09 công thức (1859 dòng), 10 đơn vị (21).
- **Không nạp** 01 dự án, 07 nhà cung cấp, 08 giá, 11–13 (mẫu hoặc tự tính): file ghi rõ là template và giá là PLACEHOLDER.
- Chỉ xem: không thêm/sửa/xoá trên giao diện, không đổi gì ở B1–B7. Cập nhật định mức = nhận file mới rồi nạp lại.

## Quy tắc dữ liệu
- Khoá là mã gốc của file (D01, W001, U16, NORM_CODE, RES_CODE, RECIPE_ID). Nạp lại: trùng mã thì cập nhật, không sinh bản sao, không xoá gì có sẵn.
- Bỏ dòng `TỔNG` cuối mỗi trang. Dòng công thức có mã định mức/tài nguyên không có thật, hoặc số lượng âm: bỏ và đếm, không chặn cả đợt.
- Cùng một cặp (định mức, tài nguyên) có thể có hai dòng công thức (file thật có 6 cặp, ví dụ `BT.M350-BN+SDS`): **giữ cả hai**, không gộp, vì gộp thì sai nghĩa định mức; QS cần xem lại ở file nguồn.
- Hệ số cho 1 đơn vị định mức = định mức × (1 + hao hụt).
- Mã `LUMP_SUM` có một dòng công thức trỏ chính nó làm tài nguyên (số lượng 1, đơn vị `lot`): giữ nguyên như file.

## Tiêu chí nghiệm thu (test `tests/test_024_dinh_muc.py`)
- **TC1** Nạp đủ bảng lõi, bỏ dòng TỔNG, nạp lại không sinh bản sao, ghi nhật ký.
- **TC2** Không có cột giá trong bảng tài nguyên.
- **TC3** Chi tiết định mức: bộ môn, WBS, đơn vị, hệ số đúng, cặp trùng giữ hai dòng, mã lạ trả 404.
- **TC4** Danh sách lọc theo bộ môn, loại công tác, trạng thái, từ khoá (không phân biệt hoa thường tiếng Việt); đếm số dòng VT/NC/MTC.
- **TC5** File sai (thiếu trang) báo tiếng Việt, không nạp gì.
- **TC6** API chỉ xem: cần quyền `qltc.view`, chưa đăng nhập bị chặn, không có API ghi.
- **TC7** Lệnh `import-norms` báo kết quả và báo cách sửa khi sai đường dẫn.

## Câu hỏi còn mở
- Giá: khi Procurement bơm giá (PRICE_MASTER), cần spec riêng (giá theo dự án, hiệu lực từ/đến).
- 3 mã `EMPTY` mà file ghi ở QC (`STH.sikag.set`, `P.SPQ.m2`, `P.SPQ.md`) nay đã có công thức trong bản v4; 6 cặp trùng chờ QS xác nhận.
- Có nối định mức với Danh mục công việc / mã chi phí / BOQ B0 hay không (file mô tả luồng Rev1 AI: BOQ → NORM → RECIPE → giá) chưa quyết.
