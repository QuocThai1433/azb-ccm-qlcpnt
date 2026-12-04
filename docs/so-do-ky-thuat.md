# Sơ đồ kỹ thuật CCM (dành cho dev)

Ngày lập: 23/11/2026. Stack dự kiến (chưa chốt): Python FastAPI + PostgreSQL (SQLite khi dev) + frontend web thuần. Nghiệp vụ chi tiết: `nghiep-vu.md`.

## 1. Kiến trúc và luồng dữ liệu
```mermaid
flowchart LR
  subgraph FE["frontend/ – Web"]
    UI_B0["B0 Hợp đồng"] --> UI_B1["B1 KH tổng thể"] --> UI_B2["B2 KH chi tiết"]
    UI_B3["B3 Nhập thực tế"] --> UI_B4["B4 Dashboard so sánh"]
    UI_B5["B5 Phiếu thay đổi"]
    UI_B7["B7 Quyết toán"]
  end
  subgraph API["backend/ – REST API"]
    AUTH["Auth + phân quyền theo dự án"]
    SVC_CT["contract_service"]
    SVC_BUD["budget_service<br/>baseline + version"]
    SVC_ACT["actual_service<br/>import Excel"]
    SVC_VAR["variance_engine<br/>EVM, EAC"]
    SVC_CHG["change_control<br/>luồng duyệt"]
    SVC_CLS["closing_service<br/>khoá kỳ"]
    AUDIT["audit_log"]
  end
  DB[("PostgreSQL / SQLite dev")]
  XLS[["File Excel: BOQ, dự toán,<br/>chấm công, hoá đơn"]]
  FE -->|JSON| AUTH
  AUTH --> SVC_CT & SVC_BUD & SVC_ACT & SVC_VAR & SVC_CHG & SVC_CLS
  XLS --> SVC_CT & SVC_ACT
  SVC_CT & SVC_BUD & SVC_ACT & SVC_CHG & SVC_CLS --> DB
  SVC_VAR -->|chỉ đọc| DB
  SVC_CHG -->|"⑤ baseline mới"| SVC_BUD
  SVC_CHG -->|"⑥ chỉ KH chi tiết"| SVC_BUD
  SVC_CT & SVC_BUD & SVC_ACT & SVC_CHG & SVC_CLS --> AUDIT
```

## 2. Mô hình dữ liệu cốt lõi
```mermaid
erDiagram
  PROJECT ||--|| CONTRACT : "B0"
  CONTRACT ||--o{ BOQ_ITEM : "gồm"
  PROJECT ||--o{ COST_CODE : "cây mã chi phí"
  PROJECT ||--o{ BUDGET_VERSION : "B1/B5 baseline v1..vN"
  BUDGET_VERSION ||--o{ BUDGET_LINE : "theo mã chi phí"
  BUDGET_LINE ||--o{ PLAN_PERIOD : "B2/B6 rã theo tháng"
  PROJECT ||--o{ ACTUAL_COST : "B3"
  COST_CODE ||--o{ ACTUAL_COST : "gắn"
  PROJECT ||--o{ PROGRESS : "B3 khối lượng hoàn thành"
  PROJECT ||--o{ CHANGE_REQUEST : "B5"
  CHANGE_REQUEST ||--o{ APPROVAL : "luồng duyệt"
  PROJECT ||--o{ PERIOD_CLOSE : "khoá kỳ / B7"
```

### 2a. Dự án và cây mã chi phí (đã làm ở spec 002, bảng thật trong CSDL)
`COST_CODE` ở sơ đồ trên là bảng `project_cost_codes`. Danh mục chuẩn của công ty là bảng riêng nên sửa chuẩn không đổi dự án đã tạo.
```mermaid
erDiagram
  PROJECTS ||--o{ PROJECT_COST_CODES : "cây mã của dự án (tối đa 4 cấp)"
  PROJECT_COST_CODES ||--o{ PROJECT_COST_CODES : "cha - con"
  PROJECT_COST_CODES ||--o{ PROJECT_CODE_DEPARTMENTS : "phòng phụ trách"
  DEPARTMENTS ||--o{ PROJECT_CODE_DEPARTMENTS : ""
  PROJECTS ||--o{ CODE_MAPPINGS : "ánh xạ mã nguồn"
  PROJECT_COST_CODES ||--o{ CODE_MAPPINGS : "mã nguồn trỏ tới nút"
  COST_CODE_TEMPLATES ||--o{ COST_CODE_TEMPLATES : "cha - con"
  COST_CODE_TEMPLATES ||--o{ TEMPLATE_CODE_DEPARTMENTS : "phòng mặc định"
  DEPARTMENTS ||--o{ TEMPLATE_CODE_DEPARTMENTS : ""
  COST_CODE_TEMPLATES }o..o{ PROJECT_COST_CODES : "sao chép lúc tạo dự án, sau đó độc lập"
  USERS |o--o{ PROJECTS : "pm_user_id (PM/SM phụ trách)"
```
Quy ước: mã so khớp không phân biệt hoa thường qua cột `code_key`; ngưỡng ⑤/⑥ lưu số nguyên "phần vạn" (5,00 % = 500); ánh xạ gỡ bằng `deleted_at` với chỉ mục duy nhất từng phần.

### 2b. Thư viện mẫu (spec 012, bảng thật trong CSDL)
File mẫu dùng chung cả hệ thống, **không thuộc dự án nào**. 8 thư mục gốc B0–B7 (cột `step_code`) tạo trong migration `0013`.
```mermaid
erDiagram
  LIBRARY_FOLDERS ||--o{ LIBRARY_FOLDERS : "cha - con (tối đa 4 cấp)"
  LIBRARY_FOLDERS ||--o{ LIBRARY_FILES : "chứa"
```
Quy ước: tên thư mục không trùng trong cùng cha (cột `name_key` viết thường, chỉ mục duy nhất từng phần theo `deleted_at IS NULL`); xoá thư mục là xoá mềm **cả cây** trong một giao dịch, các nút con mang `deleted_with_id` = id thư mục gốc của lần xoá để khôi phục dây chuyền; file lưu ngoài thư mục web, tên ngẫu nhiên, có SHA-256 (nhận thêm `xlsm`, chỉ lưu và phát lại byte).

## 3. Máy trạng thái (quyết định nhánh ⑤/⑥)
```mermaid
stateDiagram-v2
  [*] --> B0_HopDong
  B0_HopDong --> B1_KHTongThe : bàn giao xong
  B1_KHTongThe --> B2_KHChiTiet : baseline được duyệt
  B2_KHChiTiet --> B3_ThucTe : KH chi tiết được duyệt
  B3_ThucTe --> B4_SoSanh : chốt kỳ (tháng)
  B4_SoSanh --> B3_ThucTe : trong ngưỡng, sang kỳ tiếp
  B4_SoSanh --> B5_ThayDoiNganSach : vượt ngưỡng / đổi phạm vi (⑤)
  B4_SoSanh --> B6_DieuChinhChiTiet : lệch tiến độ, tổng không đổi (⑥)
  B5_ThayDoiNganSach --> B1_KHTongThe : duyệt, baseline vN+1
  B6_DieuChinhChiTiet --> B2_KHChiTiet : KH chi tiết vN+1
  B4_SoSanh --> B7_QuyetToan : hoàn thành 100%
  B7_QuyetToan --> [*]
```

## Quy tắc kỹ thuật
- `budget_service` không bao giờ UPDATE dòng của baseline đã duyệt; chỉ tạo `BUDGET_VERSION` mới.
- `variance_engine` chỉ đọc, tính PV/EV/AC, CPI = EV/AC, SPI = EV/PV, EAC = BAC/CPI.
- Ngưỡng ⑤/⑥ lưu theo dự án, không viết cứng.
- `PERIOD_CLOSE` khoá kỳ: API từ chối ghi `ACTUAL_COST` vào kỳ đã khoá.
- Mọi service ghi `audit_log`; xoá là xoá mềm (thùng rác).

## Dòng tiền theo tiến độ (spec 023, 04/12/2026)
- `cashflow_plans` (mỗi lần nhập một bản `number`), `cashflow_items` (hạng mục + ngày), `cashflow_boq_lines` (dòng BOQ: thu và chi). Không lưu tuần, kỳ, tháng: `services/cashflow.py` tính khi đọc.
- Đường cong S bằng số nguyên: `cum(T,a,D) = T·(3a²D − 2a³) // D³`; tuần = hiệu luỹ kế hai đầu, tuần cuối nhận phần dư. Thu và chi của một hạng mục dùng cùng khoảng ngày.
- Chỉ đọc B0/B1 để đối chiếu (hợp đồng, Rev hiệu lực kể cả Rev từ B5), không ghi ngược. Quyền `cashflow.view/edit`; xoá bản vào Thùng rác (`cashflow_plan`).
