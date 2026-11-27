"""Dữ liệu mẫu B1 (backend/demo_data.py): nạp được, chạy lại không trùng, đi hết quy trình duyệt."""
from sqlalchemy import func, select

from backend import cli
from backend.db import session_scope
from backend.demo_data import DEMO_PROJECT_CODE, demo_email
from backend.models import Project, Rev, RevLine
from tests.conftest import login

PW = "Mat-khau-mau-Manh-9"


def run_seed(settings):
    out: list[str] = []
    code = cli.main(["seed-demo"], settings=settings, read_password=lambda _p: PW, out=out.append)
    return code, "\n".join(out)


def test_seed_creates_project_and_rev(settings, app):
    code, text = run_seed(settings)
    assert code == 0 and DEMO_PROJECT_CODE in text and PW not in text
    with session_scope(app.state.session_factory) as db:
        p = db.scalar(select(Project).where(Project.code == DEMO_PROJECT_CODE))
        assert p.status == "LAP_NGAN_SACH" and p.pm_user_id
        rev = db.scalar(select(Rev).where(Rev.project_id == p.id))
        assert rev.status == "NHAP" and rev.number == 1
        assert db.scalar(select(func.sum(RevLine.amount)).where(RevLine.rev_id == rev.id)) == 8_700_000_000


def test_seed_twice_does_not_duplicate(settings, app):
    run_seed(settings)
    code, text = run_seed(settings)
    assert code == 0 and "đã có" in text
    with session_scope(app.state.session_factory) as db:
        assert db.scalar(select(func.count()).select_from(Project).where(Project.code == DEMO_PROJECT_CODE)) == 1


def test_seed_rejects_weak_password(settings):
    out: list[str] = []
    assert cli.main(["seed-demo"], settings=settings, read_password=lambda _p: "123", out=out.append) == 1


def test_seed_full_approval_flow(settings, app, client):
    """QS gửi → 3 phòng có tiền xác nhận → PM/SM → Tổng GĐ duyệt: Rev01 thành baseline, dự án sang Lập kế hoạch."""
    run_seed(settings)
    with session_scope(app.state.session_factory) as db:
        pid = db.scalar(select(Project.id).where(Project.code == DEMO_PROJECT_CODE))
        rid = db.scalar(select(Rev.id).where(Rev.project_id == pid))

    def as_(name):
        from fastapi.testclient import TestClient
        c = TestClient(app)
        r = c.post("/api/auth/login", json={"email": demo_email(name), "password": PW})
        assert r.status_code == 200, r.text
        c.csrf = {"X-CSRF-Token": r.json()["csrf_token"]}
        return c

    def post(c, what, **body):
        return c.post(f"/api/projects/{pid}/revs/{rid}/{what}", headers=c.csrf, json=body)

    qs = as_("qs")
    assert post(qs, "submit").status_code == 200
    depts = {d["code"]: d["id"] for d in qs.get(f"/api/projects/{pid}/revs/{rid}").json()["rev"]["departments"]}
    for who, dept in (("tp.vt", "VT"), ("tp.ccm", "CCM"), ("tp.hsse", "HSSE"), ("tp.thietbi", "THIETBI")):
        if dept in depts:
            assert post(as_(who), "confirm", department_id=depts[dept], decision="DONG_Y").status_code == 200
    assert post(as_("pm"), "approve-pm").status_code == 200
    assert post(as_("tgd"), "approve-final").status_code == 200
    with session_scope(app.state.session_factory) as db:
        assert db.get(Project, pid).status == "LAP_KE_HOACH"


def test_seed_rev_nodes_in_tree_order(settings, app):
    """Màn B1 hiện cha rồi tới các con (không xếp phẳng theo sort_order của từng cấp)."""
    from backend.services.budget_common import load_tree
    run_seed(settings)
    with session_scope(app.state.session_factory) as db:
        pid = db.scalar(select(Project.id).where(Project.code == DEMO_PROJECT_CODE))
        codes = [n.code for n in load_tree(db, pid).by_id.values()]
    assert codes[:6] == ["10", "10.01", "10.02", "20", "20.01", "20.02"]
