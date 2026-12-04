"""Thế giới thử dùng chung cho test nghiệp vụ B0 đến B6: một dự án có cây mã, đủ vai trò và người dùng.

Dùng: `def test_x(biz): c = biz.as_("dt"); ...`. Mỗi vai trò có một tài khoản `<tên>@azb.test`.
"""
import io
import zipfile

import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import Project, ProjectCostCode

TREE = [
    {"code": "10", "name": "Chi phi chung", "depts": ["CCM", "HSSE"]},
    {"code": "20", "name": "Thiet bi", "depts": ["THIETBI"], "children": [{"code": "20.01", "name": "Cau thap"}]},
    {"code": "30", "name": "Vat tu", "depts": ["VT"], "children": [
        {"code": "30.01", "name": "Xi mang", "children": [{"code": "30.01.01", "name": "PC40", "unit": "kg"},
                                                           {"code": "30.01.02", "name": "PCB30", "unit": "kg"}]},
        {"code": "30.02", "name": "Cat da"}]},
    {"code": "40", "name": "Nhan cong", "depts": ["CCM"], "children": [{"code": "40.01", "name": "Tho xay"}]},
    {"code": "50", "name": "May", "depts": ["CCM"]},
    {"code": "60", "name": "Thau phu", "depts": ["CCM"]},
    {"code": "70", "name": "Chi phi chung 2", "depts": ["CCM", "HCNS"]},
]

# (tên tài khoản, vai trò, phòng)
PEOPLE = [
    ("admin", "QT", None), ("dt", "DT", None), ("qs", "QS", None), ("pm", "PM", None), ("pm2", "PM", None),
    ("tgd", "TGD", None), ("cht", "CHT", None), ("tp.vt", "TP", "VT"), ("tp.ccm", "TP", "CCM"), ("tp.hsse", "TP", "HSSE"),
    ("nv.ccm", "NV", "CCM"), ("kt", "KT", None), ("ct.vt", "CT", "VT"), ("mh", "MH", None),
]


def pdf_bytes(text: str = "hop dong") -> bytes:
    return b"%PDF-1.4\n% " + text.encode() + b"\n%%EOF\n"


def docx_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<x/>")
        z.writestr("word/document.xml", "<w/>")
    return buf.getvalue()


class Biz:
    def __init__(self, app, project_id, ids, login_as, make_user):
        self.app, self.pid, self.node, self._login, self._make_user = app, project_id, ids, login_as, make_user
        self._cache: dict[str, object] = {}

    def as_(self, name):
        """Máy khách đã đăng nhập (một lần cho mỗi tên trong một test, để mã CSRF khớp phiên)."""
        if name not in self._cache:
            self._cache[name] = self._login(f"{name}@azb.test")
        return self._cache[name]

    def project(self):
        with session_scope(self.app.state.session_factory) as db:
            p = db.get(Project, self.pid)
            db.expunge(p)
            return p

    def set_status(self, status: str) -> None:
        with session_scope(self.app.state.session_factory) as db:
            db.get(Project, self.pid).status = status

    def set_pm(self, name: str = "pm") -> None:
        from backend.models import User
        with session_scope(self.app.state.session_factory) as db:
            uid = db.scalar(select(User.id).where(User.email == f"{name}@azb.test"))
            db.get(Project, self.pid).pm_user_id = uid

    def url(self, suffix: str) -> str:
        return f"/api/projects/{self.pid}{suffix}"


@pytest.fixture()
def biz(app, make_user, make_project, make_tree, grant, put_in_department, login_as):
    pid = make_project("B-01", "Du an thu nghiem B")
    ids = make_tree(pid, TREE)
    for name, role, dept in PEOPLE:
        uid = make_user(f"{name}@azb.test", full_name=name)
        grant(uid, role, None if role == "QT" else pid)
        if dept:
            put_in_department(uid, dept)
    b = Biz(app, pid, ids, login_as, make_user)
    b.set_pm("pm")
    return b


# ---------------------------------------------------------------- nhiều dự án (spec 022)
@pytest.fixture()
def bworld(biz, make_project, make_tree, grant, app):
    """Nhiều dự án để thử thao tác hàng loạt; `qs` có vai ở tất cả, `pm2` chỉ ở dự án nháp thứ hai.

    - `biz.pid` (B-01)  Lập ngân sách, Rev01 **nháp**          - `b.p["B-02"]` Lập ngân sách, Rev01 **nháp**
    - `b.p["B-03"]`     Lập ngân sách, Rev01 **chờ PM**        - `b.p["B-04"]` Lập ngân sách, **chưa có Rev**
    - `b.p["B-05"]`     Lập kế hoạch, Rev duyệt, kế hoạch v1 **nháp**
    - `b.p["B-06"]`     Lập kế hoạch, Rev duyệt, kế hoạch v1 **chờ PM**
    - `b.p["B-07"]`     Bàn giao, phiếu bàn giao **đã gửi** (PM/SM đã đặt)
    `pm`, `tgd` có vai ở mọi dự án; `qs` ở mọi dự án.
    """
    from datetime import date

    from backend.models import Contract, PlanVersion, Rev, RevLine, User

    b = biz
    b.p = {"B-01": b.pid}
    b.nodes = {"B-01": b.node}
    leaves = {"30.01.01": 100_000_000, "30.01.02": 50_000_000, "40.01": 90_000_000, "50": 30_000_000}
    with session_scope(app.state.session_factory) as db:
        qs_id = db.scalar(select(User.id).where(User.email == "qs@azb.test"))
        db.get(Project, b.pid).status = "LAP_NGAN_SACH"
        db.add(Contract(project_id=b.pid, number="HD-B-01", name="HD", signed_date=date(2026, 11, 1), investor="A", value=1_000_000_000))
        db.add(Rev(project_id=b.pid, number=1, status="NHAP", cycle=1, source="blank"))
    spec = {"B-02": ("LAP_NGAN_SACH", "NHAP", None), "B-03": ("LAP_NGAN_SACH", "CHO_PM", None), "B-04": ("LAP_NGAN_SACH", None, None),
            "B-05": ("LAP_KE_HOACH", "DA_DUYET", "NHAP"), "B-06": ("LAP_KE_HOACH", "DA_DUYET", "CHO_PM"), "B-07": ("BAN_GIAO", None, None)}
    for code, (status, rev_status, plan_status) in spec.items():
        pid = make_project(code, f"Du an {code}")
        node = make_tree(pid, TREE)
        grant(qs_id, "QS", pid)
        for who, role in (("pm", "PM"), ("tgd", "TGD")):
            with session_scope(app.state.session_factory) as db:
                uid = db.scalar(select(User.id).where(User.email == f"{who}@azb.test"))
            grant(uid, role, pid)
        with session_scope(app.state.session_factory) as db:
            p = db.get(Project, pid)
            p.status = status
            if status == "LAP_KE_HOACH":
                p.start_date, p.end_date, p.period1_start = date(2026, 11, 30), date(2026, 12, 27), date(2026, 11, 30)
            db.add(Contract(project_id=pid, number=f"HD-{code}", name="HD", signed_date=date(2026, 11, 1), investor="A", value=1_000_000_000))
            if rev_status:
                rev = Rev(project_id=pid, number=1, status=rev_status, cycle=1, source="blank")
                db.add(rev)
                db.flush()
                if rev_status == "DA_DUYET":
                    for c, amount in leaves.items():
                        db.add(RevLine(rev_id=rev.id, project_code_id=node[c], amount=amount))
                if plan_status:
                    db.add(PlanVersion(project_id=pid, number=1, status=plan_status, based_rev_id=rev.id))
        b.p[code] = pid
        b.nodes[code] = node
        if code == "B-07":
            from backend.models import Handover
            with session_scope(app.state.session_factory) as db:
                db.get(Project, pid).pm_user_id = db.scalar(select(User.id).where(User.email == "pm@azb.test"))
                db.add(Handover(project_id=pid, status="DA_GUI"))
    # `qs` cũng cần vai ở B-01 (biz đã gán qs theo PEOPLE); pm2 chỉ ở B-02
    with session_scope(app.state.session_factory) as db:
        pm2 = db.scalar(select(User.id).where(User.email == "pm2@azb.test"))
    grant(pm2, "PM", b.p["B-02"])
    return b
