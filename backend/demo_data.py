"""Dữ liệu mẫu để xem và thử bước B1 (Lập ngân sách) — chỉ dùng trên CSDL phát triển.

Chạy: `scripts\\du-lieu-mau.bat` (hoặc `python -X utf8 -m backend.cli seed-demo`).
Tạo (không đụng dữ liệu đang có, chạy lại không tạo trùng):
- dự án `DEMO-01` ở bước **Lập ngân sách**, PM/SM đã nhận bàn giao, hợp đồng 10 tỷ;
- cây mã chi phí mẫu và phòng phụ trách từng nhóm mã;
- mỗi vai trò một tài khoản `demo.<vai trò>@azb.test` (cùng một mật khẩu do người chạy nhập);
- một Rev01 **Nháp** có sẵn số tiền ở các mã lá (tổng 8,7 tỷ, lãi dự kiến 1,3 tỷ) để xem trang B1,
  thử Gửi lấy ý kiến → trưởng phòng xác nhận → PM/SM → Tổng GĐ duyệt.
Không dùng cho CSDL thật: tài khoản mẫu có mật khẩu chung.
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import roles as R
from .cost_codes import STATUS_BUDGET
from .errors import AppError
from .models import (Contract, Department, Project, ProjectCodeDepartment, ProjectCostCode, Rev, RevLine,
                     RoleAssignment, User, UserDepartment, normalize_email)
from .security import passwords

DEMO_PROJECT_CODE = "DEMO-01"
DEMO_DOMAIN = "azb.test"
CONTRACT_VALUE = 10_000_000_000

# (mã, tên, đơn vị, phòng phụ trách, số tiền Rev nếu là nút lá, các nút con)
TREE: list[dict] = [
    {"code": "10", "name": "Chi phí chung", "depts": ["CCM", "HSSE"], "children": [
        {"code": "10.01", "name": "Quản lý công trường", "amount": 350_000_000},
        {"code": "10.02", "name": "An toàn lao động", "depts": ["HSSE"], "amount": 120_000_000}]},
    {"code": "20", "name": "Thiết bị", "depts": ["THIETBI"], "children": [
        {"code": "20.01", "name": "Cần trục tháp", "amount": 640_000_000},
        {"code": "20.02", "name": "Giàn giáo, cốp pha", "amount": 410_000_000}]},
    {"code": "30", "name": "Vật tư", "depts": ["VT"], "children": [
        {"code": "30.01", "name": "Xi măng", "children": [
            {"code": "30.01.01", "name": "Xi măng PC40", "unit": "kg", "amount": 1_250_000_000},
            {"code": "30.01.02", "name": "Xi măng PCB30", "unit": "kg", "amount": 480_000_000}]},
        {"code": "30.02", "name": "Thép xây dựng", "unit": "kg", "amount": 1_900_000_000},
        {"code": "30.03", "name": "Cát đá", "unit": "m3", "amount": 520_000_000}]},
    {"code": "40", "name": "Nhân công", "depts": ["CCM"], "children": [
        {"code": "40.01", "name": "Thợ xây", "amount": 900_000_000},
        {"code": "40.02", "name": "Thợ cốp pha, sắt", "amount": 760_000_000}]},
    {"code": "50", "name": "Máy thi công", "depts": ["CCM"], "amount": 380_000_000},
    {"code": "60", "name": "Thầu phụ", "depts": ["CCM"], "children": [
        {"code": "60.01", "name": "Điện nước", "amount": 690_000_000},
        {"code": "60.02", "name": "Hoàn thiện", "amount": 300_000_000}]},
]

# (tên tài khoản, vai trò, phòng): mỗi vai trò đủ để thử trọn quy trình duyệt B1
PEOPLE = [
    ("qt", R.QT, None), ("qs", R.QS, None), ("pm", R.PM, None), ("tgd", R.TGD, None),
    ("tp.vt", R.TP, "VT"), ("tp.ccm", R.TP, "CCM"), ("tp.hsse", R.TP, "HSSE"), ("tp.thietbi", R.TP, "THIETBI"),
    ("dt", R.DT, None), ("cht", R.CHT, None),
]


def demo_email(name: str) -> str:
    return normalize_email(f"demo.{name}@{DEMO_DOMAIN}")


def seed_budget_demo(db: Session, password: str, min_length: int = 10) -> dict:
    """Dựng dữ liệu mẫu B1. Trả về `{"created": bool, "project_id": int, "emails": [...]}`.

    Dự án `DEMO-01` đã có thì không làm gì (`created` = False), để chạy lại an toàn.
    """
    problems = passwords.validate_policy(password, demo_email("qs"), min_length)
    if problems:
        raise AppError.from_key("password_policy", status=422, fields={"password": " ".join(problems)})
    existing = db.scalar(select(Project).where(Project.code_key == DEMO_PROJECT_CODE.casefold()))
    if existing is not None:
        return {"created": False, "project_id": existing.id, "emails": [demo_email(n) for n, _, _ in PEOPLE]}

    dept_ids = {d.code: d.id for d in db.scalars(select(Department))}
    pw_hash = passwords.hash_password(password)
    user_ids: dict[str, int] = {}
    for name, _role, dept in PEOPLE:
        user = User(email=demo_email(name), full_name=f"Demo {name}", password_hash=pw_hash,
                    must_change_password=False, is_active=True)
        db.add(user)
        db.flush()
        user_ids[name] = user.id
        if dept:
            db.add(UserDepartment(user_id=user.id, department_id=dept_ids[dept]))

    project = Project(code=DEMO_PROJECT_CODE, code_key=DEMO_PROJECT_CODE.casefold(),
                      name="Dự án mẫu: Nhà xưởng Bình Dương", location="Bình Dương", investor="Công ty ABC (mẫu)",
                      start_date=date(2026, 12, 7), end_date=date(2027, 12, 31), period1_start=date(2026, 12, 7),
                      pm_user_id=user_ids["pm"], status=STATUS_BUDGET)
    db.add(project)
    db.flush()
    for name, role, _dept in PEOPLE:
        db.add(RoleAssignment(user_id=user_ids[name], role=role, project_id=None if role == R.QT else project.id))
    db.add(Contract(project_id=project.id, number="HD-MAU-01", name="Hợp đồng thi công nhà xưởng (mẫu)",
                    signed_date=date(2026, 11, 20), investor="Công ty ABC (mẫu)", value=CONTRACT_VALUE,
                    duration_days=390))

    leaves: list[tuple[int, int]] = []   # (id nút lá, số tiền)

    def add(node: dict, parent_id: int | None, level: int, order: int) -> None:
        row = ProjectCostCode(project_id=project.id, code=node["code"], code_key=node["code"].casefold(),
                              name=node["name"], level=level, parent_id=parent_id, unit=node.get("unit"),
                              is_active=True, sort_order=order, is_custom=False)
        db.add(row)
        db.flush()
        for d in node.get("depts", ()):
            db.add(ProjectCodeDepartment(project_code_id=row.id, department_id=dept_ids[d]))
        children = node.get("children", ())
        if not children:
            leaves.append((row.id, node.get("amount", 0)))
        for i, child in enumerate(children):
            add(child, row.id, level + 1, i)

    for i, node in enumerate(TREE):
        add(node, None, 1, i)

    rev = Rev(project_id=project.id, number=1, status="NHAP", cycle=1, source="blank", bid_total_at_create=0,
              created_by=user_ids["qs"], updated_by=user_ids["qs"])
    db.add(rev)
    db.flush()
    for node_id, amount in leaves:
        db.add(RevLine(rev_id=rev.id, project_code_id=node_id, amount=amount,
                       created_by=user_ids["qs"], updated_by=user_ids["qs"]))
    db.commit()
    return {"created": True, "project_id": project.id, "emails": [demo_email(n) for n, _, _ in PEOPLE]}
