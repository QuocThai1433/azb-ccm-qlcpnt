"""Thùng rác (spec 001: TC12, TC13; spec 000: R7)."""
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, User
from backend.permissions import load_access
from backend.services import trash
from tests.conftest import Widget


@pytest.fixture()
def world(make_user, make_project, grant, widget_type):
    p1 = make_project("P1", "A")
    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    qs = make_user("qs@azb.test")
    grant(qs, "QS", p1)
    dt = make_user("dt@azb.test")        # dự thầu: không có quyền b2.edit nên không khôi phục được
    grant(dt, "DT", p1)
    outsider = make_user("ngoai@azb.test")
    return dict(p1=p1, admin=admin, qs=qs, dt=dt, outsider=outsider)


def soft_delete(app, actor_id, widget_id, reason="nhập sai"):
    with session_scope(app.state.session_factory) as db:
        trash.soft_delete(db, db.get(User, actor_id), "widget", widget_id, reason)


def test_tc12_soft_delete_and_restore_with_permission(app, world, make_widget, login_as):
    w = make_widget(project_id=world["p1"], name="Cai can xoa")
    soft_delete(app, world["qs"], w)

    with session_scope(app.state.session_factory) as db:
        row = db.get(Widget, w)
        assert row.deleted_at is not None and row.deleted_by == world["qs"] and row.delete_reason == "nhập sai"

    qs = login_as("qs@azb.test")
    listing = qs.get(f"/api/trash?project_id={world['p1']}").json()
    assert listing["total"] == 1
    item = listing["items"][0]
    assert item["type"] == "widget" and item["label"] == "Cai can xoa" and item["reason"] == "nhập sai"
    assert item["deleted_by_name"] and item["project_id"] == world["p1"]

    # Người không có quyền sửa loại bản ghi này: không thấy mục đã xoá, và khôi phục bị từ chối.
    dt = login_as("dt@azb.test")
    assert dt.get(f"/api/trash?project_id={world['p1']}").json()["total"] == 0
    assert dt.post(f"/api/trash/widget/{w}/restore", headers=dt.csrf).status_code == 403
    # Người ngoài dự án: không thấy dự án nên 404.
    out = login_as("ngoai@azb.test")
    assert out.get(f"/api/trash?project_id={world['p1']}").status_code == 404
    assert out.post(f"/api/trash/widget/{w}/restore", headers=out.csrf).status_code == 403

    # Người có quyền khôi phục: bản ghi về đúng chỗ cũ, giữ nguyên nội dung.
    assert qs.post(f"/api/trash/widget/{w}/restore", headers=qs.csrf).status_code == 200
    with session_scope(app.state.session_factory) as db:
        row = db.get(Widget, w)
        assert row.deleted_at is None and row.deleted_by is None and row.project_id == world["p1"]
        assert row.name == "Cai can xoa"
        actions = [a.action for a in db.scalars(select(AuditLog).order_by(AuditLog.id))
                   if a.action.startswith("trash.")]  # bỏ qua các dòng đăng nhập của test
    assert actions == ["trash.delete", "trash.restore"]
    assert qs.get(f"/api/trash?project_id={world['p1']}").json()["total"] == 0


def test_tc12_admin_restores_anything_and_sees_without_project(app, world, make_widget, login_as):
    w = make_widget(project_id=world["p1"])
    soft_delete(app, world["qs"], w)
    admin = login_as("admin@azb.test")
    assert admin.get("/api/trash").json()["total"] == 1       # QT xem được không cần chọn dự án
    assert admin.post(f"/api/trash/widget/{w}/restore", headers=admin.csrf).status_code == 200
    qs = login_as("qs@azb.test")
    assert qs.get("/api/trash").status_code == 422             # người thường phải chọn dự án


def test_tc12_restore_edge_cases(app, world, make_widget, login_as):
    w = make_widget(project_id=world["p1"])
    admin = login_as("admin@azb.test")
    assert admin.post(f"/api/trash/widget/{w}/restore", headers=admin.csrf).status_code == 404   # chưa bị xoá
    assert admin.post("/api/trash/khong-co-loai/1/restore", headers=admin.csrf).status_code == 404
    assert admin.post(f"/api/trash/widget/99999/restore", headers=admin.csrf).status_code == 404
    soft_delete(app, world["qs"], w)
    with pytest.raises(AppError) as err:                       # xoá lần hai bản ghi đã nằm trong thùng rác
        soft_delete(app, world["qs"], w)
    assert err.value.status == 404


def test_tc12_search_in_trash(app, world, make_widget, login_as):
    a, b = make_widget(project_id=world["p1"], name="Xi mang"), make_widget(project_id=world["p1"], name="Thep D16")
    soft_delete(app, world["qs"], a)
    soft_delete(app, world["qs"], b)
    qs = login_as("qs@azb.test")
    assert qs.get(f"/api/trash?project_id={world['p1']}&q=thep").json()["total"] == 1
    assert qs.get(f"/api/trash?project_id={world['p1']}").json()["total"] == 2


def test_tc13_cannot_delete_when_in_use(app, world, make_widget):
    w = make_widget(project_id=world["p1"], used=3)
    with pytest.raises(AppError) as err:
        soft_delete(app, world["qs"], w)
    e = err.value
    assert e.status == 409 and e.code == "in_use"
    assert "3 nơi" in e.message and "dòng thực tế: 3" in e.message and "ngừng dùng" in e.how_to_fix
    with session_scope(app.state.session_factory) as db:
        assert db.get(Widget, w).deleted_at is None            # chưa bị xoá
        assert db.scalars(select(AuditLog)).all() == []        # từ chối thì không có nhật ký xoá
    with session_scope(app.state.session_factory) as db:
        db.get(Widget, w).used_count = 0                       # gỡ hết nơi đang dùng
    soft_delete(app, world["qs"], w)
    with session_scope(app.state.session_factory) as db:
        assert db.get(Widget, w).deleted_at is not None
