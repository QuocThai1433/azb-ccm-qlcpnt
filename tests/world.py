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
