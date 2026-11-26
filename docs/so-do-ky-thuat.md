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
