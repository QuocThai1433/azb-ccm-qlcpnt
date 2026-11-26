"""Dự án của spec 002: kiểm tra dữ liệu, tạo kèm sao cây mã, PM/SM, quyền, khoá lạc quan (TC1, TC2, TC3, TC14, TC18, TC-G12)."""
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, CostCodeTemplate, Project, ProjectCodeDepartment, ProjectCostCode, RoleAssignment
from backend.services import inbox, projects as svc
from tests.conftest import api_operations

MONDAY = "2026-12-07"      # 07/12/2026 là thứ Hai (26/11/2026 là thứ Năm)
WEDNESDAY = "2026-12-02"


@pytest.fixture()
def admin(make_user, grant, login_as):
    uid = make_user("admin@azb.test", full_name="Quan Tri")
    grant(uid, "QT")
    return login_as("admin@azb.test")


def new(c, **over):
    body = {"code": "HN-01", "name": "Cao oc Ha Noi"}
    body.update(over)
    return c.post("/api/projects", headers=c.csrf, json=body)


# ---------- TC1: kiểm tra dữ liệu ----------

@pytest.mark.parametrize("over, field", [
    ({"name": ""}, "name"),
    ({"name": "   "}, "name"),
    ({"code": ""}, "code"),
    ({"code": "A"}, "code"),
    ({"code": "X" * 21}, "code"),
    ({"code": "HN 01"}, "code"),
    ({"code": "HÀ-01"}, "code"),
    ({"period1_start": WEDNESDAY}, "period1_start"),
    ({"start_date": "2026-12-10", "end_date": "2026-12-01"}, "end_date"),
    ({"threshold5": -1}, "threshold5"),
    ({"threshold5": 100.01}, "threshold5"),
    ({"threshold6": 5.123}, "threshold6"),
    ({"ncr_explain_days": 0}, "ncr_explain_days"),
    ({"ncr_explain_days": 91}, "ncr_explain_days"),
])
def test_tc1_project_validation(admin, over, field):
    r = new(admin, **over)
    assert r.status_code == 422, r.text
    assert field in r.json()["fields"], r.json()          # thông báo nêu tên trường sai


def test_tc1_duplicate_code_any_case(admin):
    assert new(admin, code="hn-01").status_code == 200     # tự đổi sang chữ hoa
    first = admin.get("/api/projects").json()["items"][0]
    assert first["code"] == "HN-01"
    for dup in ("HN-01", "hn-01", " Hn-01 "):
        r = new(admin, code=dup)
        assert r.status_code == 409 and "code" in r.json()["fields"], dup


def test_tc1_valid_project_accepts_edge_values(admin):
    r = new(admin, code="A.b_c-9", threshold5="0", threshold6=100, ncr_explain_days=90, period1_start=MONDAY,
            start_date="2026-12-07", end_date="2026-12-07")
    assert r.status_code == 200, r.text
    p = r.json()["project"]
    assert (p["threshold5"], p["threshold6"], p["ncr_explain_days"], p["period1_start"]) == (0.0, 100.0, 90, MONDAY)
    assert p["code"] == "A.B_C-9"


def test_percent_is_stored_as_integer_basis_points(admin, app):
    pid = new(admin, threshold5=5.25, threshold6="7,5").json()["project"]["id"]
    with session_scope(app.state.session_factory) as db:
        p = db.get(Project, pid)
        assert (p.threshold5_bp, p.threshold6_bp) == (525, 750)
    assert new(admin, code="DEF-1").json()["project"]["threshold5"] == 5.0   # mặc định 5,00


# ---------- TC2: dự án mới ở BAN_GIAO, có bản sao cây mã chuẩn; chỉ QT tạo ----------

def test_tc2_new_project_is_handover_and_only_admin_creates(admin, make_user, make_project, grant, login_as):
    p = new(admin).json()["project"]
    assert p["status"] == "BAN_GIAO" and p["status_name"] == "Bàn giao" and p["pm_user_id"] is None
    other = make_project("DA-X")
    for role in ("PM", "QS", "TP", "TGD"):
        uid = make_user(f"{role.lower()}@azb.test")
        grant(uid, role, other)
        c = login_as(f"{role.lower()}@azb.test")
        assert new(c, code=f"Z-{role}").status_code == 403, role


def test_tc2_new_project_has_tree_copy(admin, app, make_template, dept_id):
    make_template("30.01", "Xi mang", parent="30", depts=["HSSE"])
    make_template("30.01.01", "Xi mang PC40", parent="30.01", unit="kg")
    make_template("30.02", "Cat", parent="30", active=False)          # ngừng dùng: không sao chép
    make_template("30.02.01", "Cat vang", parent="30.02")             # con của nhánh ngừng dùng: cũng không sao chép
    pid = new(admin).json()["project"]["id"]
    with session_scope(app.state.session_factory) as db:
        rows = db.scalars(select(ProjectCostCode).where(ProjectCostCode.project_id == pid)).all()
        codes = {r.code: r for r in rows}
        assert set(codes) == {"10", "20", "30", "40", "50", "60", "70", "80", "30.01", "30.01.01"}
        assert codes["30.01.01"].parent_id == codes["30.01"].id and codes["30.01"].parent_id == codes["30"].id
        assert (codes["30"].level, codes["30.01"].level, codes["30.01.01"].level) == (1, 2, 3)
        assert codes["30.01.01"].unit == "kg" and codes["30"].is_custom is False and codes["30"].source_template_id
        # Phòng mặc định thành phòng khai riêng của nút dự án.
        links = {(r.project_code_id, r.department_id) for r in db.scalars(select(ProjectCodeDepartment))}
        assert (codes["30"].id, dept_id("VT")) in links and (codes["30.01"].id, dept_id("HSSE")) in links
        assert (codes["80"].id,) not in {(l[0],) for l in links}       # code 80 chưa có phòng (Q1)


def test_tc2_choose_branches_to_copy(admin, app):
    with session_scope(app.state.session_factory) as db:
        ids = {t.code: t.id for t in db.scalars(select(CostCodeTemplate))}
    r = new(admin, template_root_ids=[ids["30"], ids["40"]])
    assert r.status_code == 200
    with session_scope(app.state.session_factory) as db:
        codes = {c.code for c in db.scalars(select(ProjectCostCode).where(ProjectCostCode.project_id == r.json()["project"]["id"]))}
    assert codes == {"30", "40"}
    assert new(admin, code="BAD-1", template_root_ids=[999999]).status_code == 422   # nhánh không tồn tại
    assert new(admin, code="NONE-1", template_root_ids=[]).status_code == 200         # không sao chép gì cả


# ---------- TC3: sửa chuẩn không đổi dự án đã tạo ----------

def test_tc3_catalog_change_does_not_touch_existing_project(admin, app, make_template):
    make_template("30.01", "Xi mang", parent="30", depts=["VT"])
    pid = new(admin).json()["project"]["id"]

    def tree_of(project_id):
        with session_scope(app.state.session_factory) as db:
            rows = db.scalars(select(ProjectCostCode).where(ProjectCostCode.project_id == project_id).order_by(ProjectCostCode.id)).all()
            links = sorted((r.project_code_id, r.department_id, r.removed_at) for r in db.scalars(select(ProjectCodeDepartment)))
            return [(r.id, r.code, r.name, r.level, r.parent_id, r.unit, r.is_active, r.version) for r in rows], links

    before = tree_of(pid)
    with session_scope(app.state.session_factory) as db:                  # sửa tên, mã, ngừng dùng và thêm nút ở chuẩn
        t30 = db.scalar(select(CostCodeTemplate).where(CostCodeTemplate.code == "30"))
        t30.name, t30.is_active = "Vat tu (da doi ten)", False
        t3001 = db.scalar(select(CostCodeTemplate).where(CostCodeTemplate.code == "30.01"))
        t3001.code, t3001.code_key = "30.99", "30.99"
        db.add(CostCodeTemplate(code="90", code_key="90", name="Moi", level=1))
    assert tree_of(pid) == before


# ---------- TC14: đặt PM/SM ----------

def test_tc14_set_pm_assigns_role(admin, app, make_user, grant, login_as):
    pid = new(admin).json()["project"]["id"]
    pm1, pm2 = make_user("pm1@azb.test", full_name="PM Mot"), make_user("pm2@azb.test", full_name="PM Hai")
    gone = make_user("gone@azb.test", active=False)

    def pm_roles(uid):
        with session_scope(app.state.session_factory) as db:
            return db.scalars(select(RoleAssignment).where(
                RoleAssignment.user_id == uid, RoleAssignment.project_id == pid, RoleAssignment.role == "PM",
                RoleAssignment.revoked_at.is_(None))).all()

    r = admin.post(f"/api/projects/{pid}/pm", headers=admin.csrf, json={"user_id": pm1})
    assert r.status_code == 200 and r.json()["project"]["pm_user_id"] == pm1 and r.json()["project"]["pm_name"] == "PM Mot"
    assert len(pm_roles(pm1)) == 1                                       # vai trò gán cùng giao dịch
    admin.post(f"/api/projects/{pid}/pm", headers=admin.csrf, json={"user_id": pm1})
    assert len(pm_roles(pm1)) == 1                                       # đặt lại không gán trùng
    admin.post(f"/api/projects/{pid}/pm", headers=admin.csrf, json={"user_id": pm2})
    assert len(pm_roles(pm2)) == 1 and len(pm_roles(pm1)) == 1           # đổi PM không gỡ PM cũ
    assert admin.get(f"/api/projects/{pid}").json()["project"]["pm_user_id"] == pm2
    assert admin.post(f"/api/projects/{pid}/pm", headers=admin.csrf, json={"user_id": gone}).status_code == 422
    assert admin.post(f"/api/projects/{pid}/pm", headers=admin.csrf, json={"user_id": 99999}).status_code == 422
    # Chỉ QT đặt được, kể cả PM của chính dự án đó.
    c = login_as("pm2@azb.test")
    assert c.post(f"/api/projects/{pid}/pm", headers=c.csrf, json={"user_id": pm1}).status_code == 403
    # Tạo dự án kèm PM/SM cũng gán vai trò.
    p2 = new(admin, code="HN-02", pm_user_id=pm1).json()["project"]
    assert p2["pm_user_id"] == pm1
    assert new(admin, code="HN-03", pm_user_id=gone).status_code == 422
    with session_scope(app.state.session_factory) as db:
        assert db.scalar(select(Project).where(Project.code == "HN-03")) is None   # lỗi thì không tạo nửa chừng


def test_user_lookup_only_active_and_only_admin(admin, make_user, make_project, grant, login_as):
    make_user("an@azb.test", full_name="Nguyen An")
    make_user("off@azb.test", full_name="Nguyen Off", active=False)
    names = [u["full_name"] for u in admin.get("/api/user-lookup", params={"q": "nguyen"}).json()["items"]]
    assert names == ["Nguyen An"]
    pm = make_user("pm@azb.test")
    grant(pm, "PM", make_project("DA-9"))
    c = login_as("pm@azb.test")
    assert c.get("/api/user-lookup").status_code == 403


# ---------- sửa dự án, quyền, khoá lạc quan ----------

def test_pm_edits_own_project_only(admin, make_user, grant, login_as):
    p1 = new(admin, code="DA-1").json()["project"]
    p2 = new(admin, code="DA-2").json()["project"]
    uid = make_user("pm@azb.test")
    grant(uid, "PM", p1["id"])
    c = login_as("pm@azb.test")
    r = c.patch(f"/api/projects/{p1['id']}", headers=c.csrf, json={"name": "Ten moi", "threshold5": 7.5, "version": p1["version"]})
    assert r.status_code == 200 and r.json()["project"]["name"] == "Ten moi" and r.json()["project"]["threshold5"] == 7.5
    assert r.json()["project"]["permissions"] == {"edit": True, "set_pm": False, "edit_codes": False}
    assert c.patch(f"/api/projects/{p2['id']}", headers=c.csrf, json={"name": "X"}).status_code == 404   # không thấy dự án khác
    assert c.get(f"/api/projects/{p2['id']}").status_code == 404
    # Không có đường nào đổi mã hay trạng thái: trường lạ bị bỏ qua, mã vẫn nguyên.
    r = c.patch(f"/api/projects/{p1['id']}", headers=c.csrf, json={"code": "HACK", "status": "THUC_HIEN"})
    assert r.status_code == 200 and r.json()["project"]["code"] == "DA-1" and r.json()["project"]["status"] == "BAN_GIAO"


def test_edit_validation_and_empty_name_rejected(admin):
    p = new(admin).json()["project"]
    pid = p["id"]
    assert admin.patch(f"/api/projects/{pid}", headers=admin.csrf, json={"name": ""}).status_code == 422
    assert admin.patch(f"/api/projects/{pid}", headers=admin.csrf, json={"period1_start": WEDNESDAY}).status_code == 422
    assert admin.patch(f"/api/projects/{pid}", headers=admin.csrf, json={"start_date": "2026-12-10"}).status_code == 200
    r = admin.patch(f"/api/projects/{pid}", headers=admin.csrf, json={"end_date": "2026-12-01"})   # trước ngày khởi công đã lưu
    assert r.status_code == 422 and "end_date" in r.json()["fields"]
    assert admin.patch(f"/api/projects/{pid}", headers=admin.csrf, json={"ncr_explain_days": None}).status_code == 422
    assert admin.patch(f"/api/projects/{pid}", headers=admin.csrf, json={"location": None, "investor": "CDT A"}).status_code == 200


def test_tc_g12_project_edit_conflict(admin):
    p = new(admin).json()["project"]
    a = admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"name": "A", "version": p["version"]})
    assert a.status_code == 200
    b = admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"name": "B", "version": p["version"]})   # bản cũ
    assert b.status_code == 409 and b.json()["code"] == "conflict"
    assert admin.get(f"/api/projects/{p['id']}").json()["project"]["name"] == "A"


def test_period_guard_blocks_period1_change(admin, app):
    p = new(admin, period1_start=MONDAY).json()["project"]
    svc.register_period_guard(lambda db, project: True)             # giả vờ đã có kỳ được chốt
    try:
        r = admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"period1_start": "2026-12-14"})
        assert r.status_code == 409 and r.json()["code"] == "period_locked"
        # Gửi lại đúng ngày cũ hoặc sửa trường khác thì vẫn được.
        assert admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"period1_start": MONDAY}).status_code == 200
        assert admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"name": "Ten khac"}).status_code == 200
    finally:
        svc.clear_period_guards()
    assert admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"period1_start": "2026-12-14"}).status_code == 200


def test_no_api_accepts_status(app):
    """Trạng thái dự án chỉ đổi qua transition(); không body nào của API có trường `status` hay `code` ở PATCH."""
    schema = app.openapi() if app.openapi_url else None
    # openapi_url bị tắt (chặn CDN): dựng lược đồ bằng get_openapi.
    from fastapi.openapi.utils import get_openapi
    schema = get_openapi(title="t", version="1", routes=app.routes)
    update = schema["components"]["schemas"]["ProjectUpdateIn"]["properties"]
    assert "status" not in update and "code" not in update and "pm_user_id" not in update
    for name, body in schema["components"]["schemas"].items():
        assert "status" not in body.get("properties", {}) or name.endswith("Out"), name


def test_transition_table(admin, app, make_user):
    pid = new(admin).json()["project"]["id"]
    from backend.errors import AppError
    from backend.models import User
    with session_scope(app.state.session_factory) as db:
        actor = db.scalar(select(User).where(User.email == "admin@azb.test"))
        project = db.get(Project, pid)
        with pytest.raises(AppError):
            svc.transition(db, actor, project, "THUC_HIEN")               # không nhảy cóc
        svc.transition(db, actor, project, "LAP_NGAN_SACH")
        svc.transition(db, actor, project, "LAP_KE_HOACH")
        with pytest.raises(AppError):
            svc.transition(db, actor, project, "BAN_GIAO")                # không lùi
        svc.transition(db, actor, project, "THUC_HIEN")
        with pytest.raises(AppError):
            svc.transition(db, actor, project, "THUC_HIEN")


# ---------- nhật ký ----------

def test_project_writes_are_audited(admin, app, make_user):
    p = new(admin, pm_user_id=make_user("pm@azb.test")).json()["project"]
    admin.patch(f"/api/projects/{p['id']}", headers=admin.csrf, json={"name": "Ten moi"})
    with session_scope(app.state.session_factory) as db:
        actions = [a.action for a in db.scalars(select(AuditLog).where(AuditLog.project_id == p["id"]))]
    assert {"project.create", "role.grant", "project.update"} <= set(actions)


# ---------- việc chờ tôi và danh sách ----------

def test_inbox_project_without_pm_for_admin_only(admin, make_user, grant, login_as, inbox_providers):
    inbox_providers.register_provider("project_no_pm", svc._inbox_projects_without_pm)
    p = new(admin).json()["project"]
    items = admin.get("/api/inbox").json()["items"] if "items" in admin.get("/api/inbox").json() else admin.get("/api/inbox").json()
    assert any(i["kind"] == "project_no_pm" and i["project_id"] == p["id"] for i in items)
    admin.post(f"/api/projects/{p['id']}/pm", headers=admin.csrf, json={"user_id": make_user("pm@azb.test")})
    again = admin.get("/api/inbox").json()
    again = again["items"] if "items" in again else again
    assert not any(i["kind"] == "project_no_pm" for i in again)
    uid = make_user("qs@azb.test")
    grant(uid, "QS", p["id"])
    c = login_as("qs@azb.test")
    r = c.get("/api/inbox").json()
    assert not any(i["kind"] == "project_no_pm" for i in (r["items"] if "items" in r else r))
    _ = inbox


def test_project_list_shows_pm_name_and_new_fields(admin, make_user):
    pm = make_user("pm@azb.test", full_name="Le PM")
    new(admin, code="DA-1", pm_user_id=pm, location="Ha Noi")
    item = admin.get("/api/projects").json()["items"][0]
    assert item["pm_name"] == "Le PM" and item["location"] == "Ha Noi" and item["status"] == "BAN_GIAO"


# ---------- TC18 (phần quyền): ai sửa được danh mục chuẩn ----------

def test_tc18_catalog_permission(make_user, make_project, grant, put_in_department, login_as):
    p = make_project("DA-1")
    cases = {
        "qt@azb.test": (("QT", None), None, True),
        "tp.ccm@azb.test": (("TP", p), "CCM", True),
        "nv.ccm@azb.test": (("NV", p), "CCM", True),
        "ccm.norole@azb.test": (None, "CCM", False),           # thuộc P.CCM nhưng chưa có vai trò TP/NV nào
        "tp.vt@azb.test": (("TP", p), "VT", False),            # TP phòng khác
        "qs@azb.test": (("QS", p), None, False),               # QS không sửa danh mục chuẩn
        "pm@azb.test": (("PM", p), None, False),
        "qs.ccm@azb.test": (("QS", p), "CCM", False),          # QS thuộc P.CCM nhưng vai trò QS không nằm trong danh sách
    }
    for email, (role, dept, expected) in cases.items():
        uid = make_user(email)
        if role:
            grant(uid, role[0], role[1])
        if dept:
            put_in_department(uid, dept)
        c = login_as(email)
        assert c.get("/api/auth/me").json()["can_edit_catalog"] is expected, email


def test_all_new_project_routes_require_login(client):
    for method, path in [("get", "/api/user-lookup"), ("post", "/api/projects"), ("patch", "/api/projects/1"),
                         ("post", "/api/projects/1/pm")]:
        assert getattr(client, method)(path).status_code in (401, 403), path
    _ = api_operations
