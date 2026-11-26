"""Nhật ký hoạt động (spec 001: TC2 phần nhật ký, TC11; spec 000: TC-G8)."""
import json
from datetime import timedelta

import pytest
from sqlalchemy import select, text

from backend import clock
from backend.db import session_scope
from backend.models import AuditLog
from backend.services import audit
from tests.conftest import GOOD_PASSWORD, api_operations, login

SECRET_MARKERS = ("scrypt$", "password_hash", GOOD_PASSWORD, "Mat-khau-moi-manh-2")


def all_entries(app):
    with session_scope(app.state.session_factory) as db:
        return db.scalars(select(AuditLog).order_by(AuditLog.id)).all()


# ---------- TC11: chỉ thêm, không sửa hay xoá ----------

def test_tc11_database_triggers_block_update_and_delete(app):
    with session_scope(app.state.session_factory) as db:
        audit.record(db, action="test.one", email="a@azb.test", summary="gốc")
    for sql in ("UPDATE audit_log SET summary = 'đã sửa'", "DELETE FROM audit_log"):
        with pytest.raises(Exception) as err:
            with session_scope(app.state.session_factory) as db:
                db.execute(text(sql))
        assert "Nhật ký chỉ được thêm" in str(err.value)
    rows = all_entries(app)
    assert len(rows) == 1 and rows[0].summary == "gốc"


def test_tc11_no_mutation_api_on_audit_log(app):
    ops = [op for op in api_operations(app) if op[1].startswith("/api/audit-log")]
    assert ops == [("GET", "/api/audit-log")]


def test_audit_entries_are_timestamped_with_fake_clock(app, fake_clock):
    with session_scope(app.state.session_factory) as db:
        audit.record(db, action="test.one")
    assert all_entries(app)[0].at == fake_clock.current


def test_audit_redacts_sensitive_fields(app):
    with session_scope(app.state.session_factory) as db:
        audit.record(db, action="test.secret", before={"password_hash": "scrypt$x", "name": "A"},
                     after={"nested": {"temp_password": "abc", "token": "t"}, "list": [{"CSRF_token": "z"}], "ok": 1})
    entry = all_entries(app)[0]
    assert json.loads(entry.before_json) == {"name": "A", "password_hash": "***"}
    after = json.loads(entry.after_json)
    assert after["nested"] == {"temp_password": "***", "token": "***"} and after["list"] == [{"CSRF_token": "***"}]
    assert after["ok"] == 1


# ---------- TC2: mỗi lần đăng nhập thành công, thất bại, bị chặn đều có nhật ký ----------

def test_tc2_every_login_attempt_is_logged(app, client, make_user, fake_clock):
    make_user("a@azb.test", GOOD_PASSWORD)
    for _ in range(5):
        login(client, password="sai-mat-khau-1")
    login(client)  # lần 6 đúng mật khẩu nhưng đang khoá
    fake_clock.advance(minutes=16)
    login(client)  # vào được
    actions = [e.action for e in all_entries(app)]
    assert actions == ["auth.login_failed"] * 5 + ["auth.login_blocked", "auth.login"]
    failed = all_entries(app)[0]
    assert failed.user_id is None and failed.email_snapshot == "a@azb.test"  # chưa biết ai, vẫn ghi email gõ vào


# ---------- TC11: bộ lọc, trước/sau, quyền xem ----------

@pytest.fixture()
def audit_world(app, fake_clock, make_user, make_project, grant, login_as):  # đồng hồ giả phải có trước khi đăng nhập
    p1, p2 = make_project("P1", "A"), make_project("P2", "B")
    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    pm1 = make_user("pm1@azb.test")
    grant(pm1, "PM", p1)
    qs = make_user("qs@azb.test")
    grant(qs, "QS", p1)
    c = login_as("admin@azb.test")
    uid = make_user("nv@azb.test", full_name="Goc")
    c.patch(f"/api/users/{uid}", headers=c.csrf, json={"full_name": "Moi"})
    c.post(f"/api/users/{uid}/roles", headers=c.csrf, json={"role": "QS", "project_id": p1})
    c.post(f"/api/users/{uid}/roles", headers=c.csrf, json={"role": "QS", "project_id": p2})
    return dict(c=c, p1=p1, p2=p2, uid=uid, admin=admin, pm1=pm1, qs=qs)


def test_tc11_filters_before_after_and_paging(audit_world, fake_clock):
    c, w = audit_world["c"], audit_world
    allr = c.get("/api/audit-log").json()
    assert allr["total"] >= 4 and allr["items"][0]["id"] > allr["items"][-1]["id"]  # mới nhất trước

    upd = c.get("/api/audit-log?action=user.update").json()["items"]
    assert len(upd) == 1 and upd[0]["before"]["full_name"] == "Goc" and upd[0]["after"]["full_name"] == "Moi"
    assert upd[0]["user_name"] and upd[0]["object_type"] == "user" and upd[0]["object_id"] == w["uid"]
    assert all(i["action"].startswith("role.") for i in c.get("/api/audit-log?action=role").json()["items"])
    assert c.get(f"/api/audit-log?project_id={w['p1']}").json()["total"] == 1
    assert c.get(f"/api/audit-log?user_id={w['admin']}").json()["total"] >= 3
    assert c.get("/api/audit-log?q=Gán vai trò").json()["total"] == 2
    assert c.get("/api/audit-log?object_type=role_assignment").json()["total"] == 2
    assert len(c.get("/api/audit-log?page_size=2").json()["items"]) == 2

    far = (fake_clock.current + timedelta(days=1)).isoformat()
    assert c.get("/api/audit-log", params={"date_from": far}).json()["total"] == 0
    assert c.get("/api/audit-log", params={"date_to": far}).json()["total"] >= 4


def test_tc11_pm_sees_only_own_project_others_forbidden(audit_world, login_as, client):
    w = audit_world
    pm = login_as("pm1@azb.test")
    mine = pm.get("/api/audit-log").json()
    assert mine["total"] == 1 and mine["items"][0]["project_id"] == w["p1"]   # không thấy nhật ký hệ thống hay dự án khác
    assert pm.get(f"/api/audit-log?project_id={w['p2']}").status_code == 404
    assert login_as("qs@azb.test").get("/api/audit-log").status_code == 403
    assert client.get("/api/audit-log").status_code == 401


# ---------- TC-G8: mọi thao tác ghi đều để lại nhật ký ----------

# Mỗi thao tác ghi của API phải có mặt ở đây kèm hành động nhật ký mong đợi. Thêm route ghi mới mà quên
# khai báo (và quên ghi nhật ký) thì test này đỏ.
AUDITED_WRITES = {
    ("POST", "/api/auth/login"): "auth.login",
    ("POST", "/api/auth/logout"): "auth.logout",
    ("POST", "/api/auth/change-password"): "auth.change_password",
    ("POST", "/api/auth/register"): "registration.submit",
    ("POST", "/api/registrations/{request_id}/approve"): "registration.approve",
    ("POST", "/api/registrations/{request_id}/reject"): "registration.reject",
    ("POST", "/api/users"): "user.create",
    ("PATCH", "/api/users/{user_id}"): "user.update",
    ("POST", "/api/users/{user_id}/reset-password"): "user.reset_password",
    ("POST", "/api/users/{user_id}/deactivate"): "user.deactivate",
    ("POST", "/api/users/{user_id}/activate"): "user.activate",
    ("POST", "/api/users/{user_id}/roles"): "role.grant",
    ("POST", "/api/users/{user_id}/roles/{assignment_id}/revoke"): "role.revoke",
    ("POST", "/api/departments"): "department.create",
    ("PATCH", "/api/departments/{dept_id}"): "department.update",
    ("POST", "/api/trash/{type_name}/{obj_id}/restore"): "trash.restore",
    # spec 002: dự án
    ("POST", "/api/projects"): "project.create",
    ("PATCH", "/api/projects/{project_id}"): "project.update",
    ("POST", "/api/projects/{project_id}/pm"): "project.set_pm",
    # spec 002: danh mục mã chuẩn và cây mã dự án
    ("POST", "/api/cost-code-catalog"): "catalog_code.create",
    ("PATCH", "/api/cost-code-catalog/{node_id}"): "catalog_code.update",
    ("POST", "/api/cost-code-catalog/{node_id}/deactivate"): "catalog_code.deactivate",
    ("POST", "/api/cost-code-catalog/{node_id}/activate"): "catalog_code.activate",
    ("POST", "/api/cost-code-catalog/{node_id}/trash"): "trash.delete",
    ("PUT", "/api/cost-code-catalog/{node_id}/departments"): "catalog_code.departments",
    ("POST", "/api/projects/{project_id}/cost-codes"): "project_code.create",
    ("PATCH", "/api/projects/{project_id}/cost-codes/{node_id}"): "project_code.update",
    ("POST", "/api/projects/{project_id}/cost-codes/{node_id}/deactivate"): "project_code.deactivate",
    ("POST", "/api/projects/{project_id}/cost-codes/{node_id}/activate"): "project_code.activate",
    ("POST", "/api/projects/{project_id}/cost-codes/{node_id}/trash"): "trash.delete",
    ("PUT", "/api/projects/{project_id}/cost-codes/{node_id}/departments"): "project_code.departments",
    # spec 002: ánh xạ mã và nhập Excel
    ("POST", "/api/projects/{project_id}/code-mappings"): "code_mapping.create",
    ("PATCH", "/api/projects/{project_id}/code-mappings/{mapping_id}"): "code_mapping.update",
    ("POST", "/api/projects/{project_id}/code-mappings/{mapping_id}/remove"): "code_mapping.remove",
    ("POST", "/api/cost-code-catalog/import"): "import.cost_tree",
    ("POST", "/api/projects/{project_id}/cost-codes/import"): "import.cost_tree",
    ("POST", "/api/projects/{project_id}/code-mappings/import"): "import.mappings",
}


def test_every_write_records_audit(app, client, make_user, make_project, grant, login_as, make_widget, widget_type,
                                   dept_id):
    writes = {op for op in api_operations(app) if op[0] != "GET"}
    from tests.audited_routes import EXTERNAL   # route của spec 003 trở đi: mỗi file test tính năng tự kiểm nhật ký
    writes -= set(EXTERNAL)
    assert writes <= set(AUDITED_WRITES), f"Route ghi chưa khai báo nhật ký: {sorted(writes - set(AUDITED_WRITES))}"

    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    p1 = make_project("P1", "A")
    c = login_as("admin@azb.test")
    created = c.post("/api/users", headers=c.csrf, json={"email": "moi@azb.test", "full_name": "Moi"}).json()
    uid, temp = created["user"]["id"], created["temp_password"]
    c.patch(f"/api/users/{uid}", headers=c.csrf, json={"full_name": "Moi 2"})
    reset = c.post(f"/api/users/{uid}/reset-password", headers=c.csrf).json()["temp_password"]
    c.post(f"/api/users/{uid}/deactivate", headers=c.csrf)
    c.post(f"/api/users/{uid}/activate", headers=c.csrf)
    role = c.post(f"/api/users/{uid}/roles", headers=c.csrf, json={"role": "QS", "project_id": p1}).json()
    c.post(f"/api/users/{uid}/roles/{role['user']['roles'][0]['id']}/revoke", headers=c.csrf)
    dept = c.post("/api/departments", headers=c.csrf, json={"code": "MOI", "name": "Phong moi"}).json()["department"]
    c.patch(f"/api/departments/{dept['id']}", headers=c.csrf, json={"name": "Phong moi 2"})
    proj = c.post("/api/projects", headers=c.csrf, json={"code": "AUD-1", "name": "Du an nhat ky"}).json()["project"]
    c.patch(f"/api/projects/{proj['id']}", headers=c.csrf, json={"name": "Du an nhat ky 2"})
    c.post(f"/api/projects/{proj['id']}/pm", headers=c.csrf, json={"user_id": uid})
    cat = c.post("/api/cost-code-catalog", headers=c.csrf, json={"code": "91", "name": "Chuan moi", "allow_out_of_range": True}).json()["node"]
    c.patch(f"/api/cost-code-catalog/{cat['id']}", headers=c.csrf, json={"name": "Chuan moi 2"})
    c.post(f"/api/cost-code-catalog/{cat['id']}/deactivate", headers=c.csrf, json={})
    c.post(f"/api/cost-code-catalog/{cat['id']}/activate", headers=c.csrf, json={})
    c.put(f"/api/cost-code-catalog/{cat['id']}/departments", headers=c.csrf, json={"department_ids": []})
    assert c.post(f"/api/cost-code-catalog/{cat['id']}/trash", headers=c.csrf, json={"reason": "thu"}).status_code == 200
    base = f"/api/projects/{proj['id']}/cost-codes"
    root30 = next(n["id"] for n in c.get(base).json()["items"] if n["code"] == "30")
    node = c.post(base, headers=c.csrf, json={"parent_id": root30, "code": "30.01", "name": "Xi mang"}).json()["node"]
    c.patch(f"{base}/{node['id']}", headers=c.csrf, json={"name": "Xi mang PC40"})
    c.post(f"{base}/{node['id']}/deactivate", headers=c.csrf, json={})
    c.post(f"{base}/{node['id']}/activate", headers=c.csrf, json={})
    c.put(f"{base}/{node['id']}/departments", headers=c.csrf, json={"department_ids": []})
    assert c.post(f"{base}/{node['id']}/trash", headers=c.csrf, json={}).status_code == 200
    mp = c.post(f"/api/projects/{proj['id']}/code-mappings", headers=c.csrf,
                json={"source": "BRAVO", "source_code": "AUD1", "project_code_id": root30}).json()["mapping"]
    c.patch(f"/api/projects/{proj['id']}/code-mappings/{mp['id']}", headers=c.csrf, json={"source_code": "AUD2"})
    assert c.post(f"/api/projects/{proj['id']}/code-mappings/{mp['id']}/remove", headers=c.csrf).status_code == 200

    def excel_import(url, rows, head):
        from io import BytesIO

        from openpyxl import Workbook
        wb = Workbook()
        wb.active.append(head)
        for r in rows:
            wb.active.append(list(r))
        buf = BytesIO()
        wb.save(buf)
        data = buf.getvalue()
        files = {"file": ("nhat-ky.xlsx", data, "application/octet-stream")}
        sha = c.post(url, headers=c.csrf, files=files, data={"mode": "preview"}).json()["sha256"]
        files = {"file": ("nhat-ky.xlsx", data, "application/octet-stream")}
        assert c.post(url, headers=c.csrf, files=files, data={"mode": "commit", "expected_sha256": sha}).status_code == 200

    tree_head = ["Mã", "Tên", "Mã cha", "Đơn vị tính", "Phòng"]
    excel_import("/api/cost-code-catalog/import", [("30.88", "Nhap", "30", "", "")], tree_head)
    excel_import(f"{base}/import", [("30.88", "Nhap", "30", "", "")], tree_head)
    excel_import(f"/api/projects/{proj['id']}/code-mappings/import", [("Bravo", "AUD9", "30")], ["Nguồn", "Mã nguồn", "Mã chi phí của dự án"])
    w = make_widget(project_id=p1, deleted_by=admin)
    assert c.post(f"/api/trash/widget/{w}/restore", headers=c.csrf).status_code == 200

    for name in ("duyet", "tuchoi"):   # đăng ký công khai rồi duyệt / từ chối (spec 009)
        assert client.post("/api/auth/register", json={
            "email": f"{name}@azb.test", "full_name": name, "department_id": dept_id("VT"),
            "password": GOOD_PASSWORD, "password_confirm": GOOD_PASSWORD}).status_code == 200
    listed = c.get("/api/registrations").json()["items"]
    by_email = {i["email"]: i["id"] for i in listed}
    assert c.post(f"/api/registrations/{by_email['duyet@azb.test']}/approve", headers=c.csrf).status_code == 200
    assert c.post(f"/api/registrations/{by_email['tuchoi@azb.test']}/reject", headers=c.csrf,
                  json={"reason": "Khong ro"}).status_code == 200

    new_pw = "Mat-khau-moi-manh-2"
    u = login_as("moi@azb.test", reset)   # auth.login
    assert u.post("/api/auth/change-password", headers=u.csrf,
                  json={"current_password": reset, "new_password": new_pw}).status_code == 200
    assert u.post("/api/auth/logout", headers=u.csrf).status_code == 200

    entries = all_entries(app)
    recorded = {e.action for e in entries}
    missing = set(AUDITED_WRITES.values()) - recorded
    assert not missing, f"Thiếu nhật ký cho: {sorted(missing)}"
    for e in entries:
        blob = " ".join(str(x) for x in (e.summary, e.before_json, e.after_json, e.email_snapshot))
        assert not any(m in blob for m in SECRET_MARKERS + (temp, reset)), f"Nhật ký {e.action} lộ bí mật"
    assert all(e.at is not None and e.action for e in entries)
