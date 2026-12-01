"""Danh sách vai trò cố định (spec 000 mục 6).

Vai trò là hằng số trong mã vì quyền của từng vai trò nằm trong `permissions.py`. Chỉ QT là vai trò
toàn hệ thống; mọi vai trò khác được gán theo từng dự án.
"""

QT = "QT"      # Quản trị hệ thống
DT = "DT"      # Phòng dự thầu
QS = "QS"      # QS dự án
CHT = "CHT"    # Chỉ huy trưởng
PM = "PM"      # PM/SM (quản lý dự án)
TP = "TP"      # Trưởng phòng (quyền theo phòng/nhóm code)
NV = "NV"      # Nhân viên phòng ban (quyền theo phòng/nhóm code)
KT = "KT"      # Kế toán
MH = "MH"      # Mua hàng
CT = "CT"      # Công trường (nhập liệu)
TGD = "TGD"    # Tổng Giám đốc
GS = "GS"      # Giám sát (QLTC: ký thông báo thanh toán, chỉ xem)
TK = "TK"      # Thư ký (QLTC: chỉ xem)
CTDA = "CTDA"  # Chủ trì dự án (QLTC: lập kế hoạch ký kết, báo cáo tài chính)

ROLE_NAMES: dict[str, str] = {
    QT: "Quản trị hệ thống",
    DT: "Phòng dự thầu",
    QS: "QS dự án",
    CHT: "Chỉ huy trưởng",
    PM: "PM/SM",
    TP: "Trưởng phòng",
    NV: "Nhân viên phòng ban",
    KT: "Kế toán",
    MH: "Mua hàng",
    CT: "Công trường",
    TGD: "Tổng Giám đốc",
    GS: "Giám sát",
    TK: "Thư ký",
    CTDA: "Chủ trì dự án",
}

SYSTEM_ROLES = frozenset({QT})                          # gán không kèm dự án
PROJECT_ROLES = frozenset(ROLE_NAMES) - SYSTEM_ROLES    # gán kèm một dự án

# Mã phòng được hệ thống coi là phòng tổng hợp: thấy mọi code của dự án (spec 000 mục 5).
CCM_DEPARTMENT_CODE = "CCM"
