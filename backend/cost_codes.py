"""Hằng số của dự án và cây mã chi phí (spec 002, plan 002 mục 3 và 6).

Muốn thêm một **nguồn ánh xạ** hay một **đơn vị tính**: thêm một dòng vào `SOURCES` hoặc `UNITS` bên dưới,
không phải sửa chỗ nào khác (giao diện lấy danh sách qua API).
"""

# Nguồn dữ liệu khác dùng mã khác mã chuẩn (spec 002 mục 5). Khoá lưu trong CSDL, tên hiển thị cho người dùng.
SOURCES: dict[str, str] = {
    "BRAVO": "Bravo",
    "CONG_TRUONG": "Excel công trường",
    "MA_CU": "Mã cũ của công ty",
    "KHAC": "Nguồn khác",
}

# Đơn vị tính cho nút cấp 3–4 (Q18, đề xuất đã duyệt 26/11/2026).
UNITS: tuple[str, ...] = ("m", "m2", "m3", "kg", "tấn", "cái", "bộ", "ca", "giờ", "công", "tháng", "trọn gói")

# Trạng thái dự án theo spec 000 mục 8. Chỉ dịch vụ chuyển trạng thái được đổi (không có API nhận trường này).
STATUS_HANDOVER = "BAN_GIAO"
STATUS_BUDGET = "LAP_NGAN_SACH"
STATUS_PLAN = "LAP_KE_HOACH"
STATUS_RUNNING = "THUC_HIEN"
STATUS_CLOSED = "DONG"
PROJECT_STATUSES = (STATUS_HANDOVER, STATUS_BUDGET, STATUS_PLAN, STATUS_RUNNING, STATUS_CLOSED)
STATUS_NAMES: dict[str, str] = {
    STATUS_HANDOVER: "Bàn giao",
    STATUS_BUDGET: "Lập ngân sách",
    STATUS_PLAN: "Lập kế hoạch",
    STATUS_RUNNING: "Thực hiện",
    STATUS_CLOSED: "Đã đóng",
}

# Độ dài tối đa.
PROJECT_CODE_MIN, PROJECT_CODE_MAX = 2, 20
CODE_MAX = 30            # mã nút (danh mục chuẩn và dự án)
SOURCE_CODE_MAX = 50     # mã nguồn của ánh xạ
NAME_MAX = 300

# Cây mã.
MAX_LEVEL = 4
LEVEL1_MIN, LEVEL1_MAX = 10, 80          # dải mã cấp 1
LEVEL2_ROOT_MAX = 70                     # cấp 2 chỉ dưới code 10–70
LEVEL4_ROOT_MAX = 60                     # cấp 4 (vật tư, thiết bị) chỉ dưới code 10–60

# Ngưỡng phần trăm lưu bằng "phần vạn": 5,00 % = 500 (không dùng số thực, R1).
THRESHOLD_MIN_BP, THRESHOLD_MAX_BP = 0, 10000
THRESHOLD_DEFAULT_BP = 500
NCR_DAYS_MIN, NCR_DAYS_MAX, NCR_DAYS_DEFAULT = 1, 90, 7

# Nhập Excel (plan 002 mục 6).
IMPORT_MAX_BYTES = 25 * 1024 * 1024          # 25 MB (nâng từ 10 MB ngày 27/11/2026: tệp ngân sách "in ký" nặng hơn 10 MB)
IMPORT_MAX_UNCOMPRESSED = 100 * 1024 * 1024  # 100 MB sau khi giải nén (chặn "zip bomb")
IMPORT_MAX_ROWS = 5000
