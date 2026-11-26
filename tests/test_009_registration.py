"""Tự đăng ký, chờ Quản trị viên duyệt (spec 009: TC1–TC8, cùng các test bổ sung ở tasks.md)."""
import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, create_engine

from backend.config import load_settings
from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, RegistrationAttempt, RegistrationRequest, RoleAssignment, User
from backend.permissions import load_access
from backend.security import rate_limit
from tests.conftest import GOOD_PASSWORD, alembic_config, login

REGISTER = "/api/auth/register"
NEUTRAL_KEYS = {"ok", "message"}


@pytest.fixture()
def payload(dept_id):
    """Dữ liệu form đăng ký hợp lệ; ghi đè từng trường bằng tham số."""

    def _payload(**overrides):
        data = {"email": "moi@azb.test", "full_name": "Nguyen Van Moi", "department_id": dept_id("VT"),
                "password": GOOD_PASSWORD, "password_confirm": GOOD_PASSWORD}
        data.update(overrides)
        return data

    return _payload


@pytest.fixture()
def admin_client(make_user, grant, login_as):
    uid = make_user("qt@azb.test")
    grant(uid, "QT")
    return login_as("qt@azb.test")


def count(app, model):
    with session_scope(app.state.session_factory) as db:
        return db.scalar(select(func.count()).select_from(model))


def request_row(app, email):
    with session_scope(app.state.session_factory) as db:
        row = db.scalar(select(RegistrationRequest).where(RegistrationRequest.email == email))
        return None if row is None else (row.id, row.status)


# ---------- T901 cấu hình ----------

def test_config_defaults_and_validation():
    s = load_settings({})
    assert s.register_enabled is True
    assert s.register_email_domain == "azb.com.vn"
    assert s.register_max_per_hour == 5
    s = load_settings({"CCM_SELF_REGISTER": "0", "CCM_REGISTER_EMAIL_DOMAIN": " @Cong-Ty.VN ",
                       "CCM_REGISTER_MAX_PER_HOUR": "9"})
    assert (s.register_enabled, s.register_email_domain, s.register_max_per_hour) == (False, "cong-ty.vn", 9)
    for bad in ("0", "abc"):
        with pytest.raises(ValueError):
            load_settings({"CCM_REGISTER_MAX_PER_HOUR": bad})


def test_env_example_lists_new_variables():
    from backend.config import ROOT
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    for name in ("CCM_SELF_REGISTER", "CCM_REGISTER_EMAIL_DOMAIN", "CCM_REGISTER_MAX_PER_HOUR"):
        assert name in text


# ---------- T902 migration ----------

def test_migration_0005_up_down(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    cfg = alembic_config(url)
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    assert {"registration_requests", "registration_attempts"} <= set(inspect(engine).get_table_names())
    command.downgrade(cfg, "0004")
    assert not {"registration_requests", "registration_attempts"} & set(inspect(create_engine(url)).get_table_names())
    command.upgrade(cfg, "head")
    assert "registration_requests" in inspect(create_engine(url)).get_table_names()


# ---------- TC1 ----------

def test_tc1_pending_cannot_login_no_role(client, app, payload):
    r = client.post(REGISTER, json=payload())
    assert r.status_code == 200 and r.json()["ok"] is True
    assert request_row(app, "moi@azb.test")[1] == "pending"
    with session_scope(app.state.session_factory) as db:
        assert db.scalar(select(User).where(User.email == "moi@azb.test")) is None   # chưa có tài khoản thật
        assert db.scalar(select(func.count()).select_from(RoleAssignment)) == 0
    r = login(client, "moi@azb.test", GOOD_PASSWORD)
    assert r.status_code == 403 and r.json()["code"] == "registration_pending"
    assert "csrf_token" not in r.json() and "ccm_session" not in client.cookies
    assert client.get("/api/auth/me").status_code == 401   # không có phiên


# ---------- TC2 ----------

@pytest.mark.parametrize("email", ["x@gmail.com", "x@azb.test.evil.com", "x@evil.com", "x@xazb.test",
                                   "x@sub.azb.test", "khong-co-a-cong", ""])
def test_tc2_wrong_domain_rejected(client, app, payload, email):
    r = client.post(REGISTER, json=payload(email=email))
    assert r.status_code == 422
    body = r.json()
    assert "email" in body["fields"]
    if "@" in email:
        assert "azb.test" in body["fields"]["email"] or "azb.test" in body["how_to_fix"]
    assert count(app, RegistrationRequest) == 0


def test_tc2_domain_case_insensitive_and_normalized(client, app, payload):
    assert client.post(REGISTER, json=payload(email="  Moi.Hoa@AZB.TEST ")).status_code == 200
    assert request_row(app, "moi.hoa@azb.test") is not None


# ---------- TC3 ----------

@pytest.mark.parametrize("over,field", [
    ({"password": "Ngan1", "password_confirm": "Ngan1"}, "password"),
    ({"password": "moi@azb.test", "password_confirm": "moi@azb.test"}, "password"),
    ({"password": "aaaaaaaaaaaa", "password_confirm": "aaaaaaaaaaaa"}, "password"),
    ({"password_confirm": "Khac-mat-khau-1"}, "password_confirm"),
    ({"full_name": "   "}, "full_name"),
    ({"department_id": 99999}, "department_id"),
])
def test_tc3_weak_password_rejected(client, app, payload, over, field):
    r = client.post(REGISTER, json=payload(**over))
    assert r.status_code == 422, r.text
    assert field in r.json()["fields"]
    assert count(app, RegistrationRequest) == 0


def test_inactive_department_rejected(client, app, payload, dept_id, admin_client):
    vt = dept_id("VT")
    r = admin_client.patch(f"/api/departments/{vt}", json={"is_active": False}, headers=admin_client.csrf)
    assert r.status_code == 200, r.text
    r = client.post(REGISTER, json=payload(department_id=vt))
    assert r.status_code == 422 and "department_id" in r.json()["fields"]


# ---------- TC4 ----------

def test_tc4_existing_email_same_response(fake_clock, client, app, payload, make_user, admin_client):
    fresh = client.post(REGISTER, json=payload(email="la@azb.test"))
    make_user("co.san@azb.test")
    make_user("vo.hieu@azb.test", active=False)
    assert client.post(REGISTER, json=payload(email="cho@azb.test")).status_code == 200
    assert client.post(REGISTER, json=payload(email="tu.choi@azb.test")).status_code == 200
    rid = request_row(app, "tu.choi@azb.test")[0]
    assert admin_client.post(f"/api/registrations/{rid}/reject", json={}, headers=admin_client.csrf).status_code == 200

    fake_clock.advance(minutes=35)
    admin_client.get("/api/registrations")   # giữ phiên của quản trị viên khỏi hết hạn do không thao tác
    fake_clock.advance(minutes=30)           # tổng hơn 1 giờ: không chạm giới hạn số lần nộp (TC8)
    before_requests = count(app, RegistrationRequest)
    for email in ("co.san@azb.test", "vo.hieu@azb.test", "cho@azb.test", "tu.choi@azb.test"):
        r = client.post(REGISTER, json=payload(email=email))
        assert (r.status_code, r.json()) == (fresh.status_code, fresh.json()), email
    assert count(app, RegistrationRequest) == before_requests       # không tạo thêm dòng nào
    with session_scope(app.state.session_factory) as db:
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "registration.duplicate")) == 4


# ---------- TC5 ----------

def test_tc5_only_admin_reviews(client, app, payload, make_user, login_as, admin_client):
    client.post(REGISTER, json=payload())
    rid = request_row(app, "moi@azb.test")[0]
    calls = [("GET", "/api/registrations", None), ("POST", f"/api/registrations/{rid}/approve", {}),
             ("POST", f"/api/registrations/{rid}/reject", {})]
    for method, url, body in calls:                     # chưa đăng nhập
        assert client.request(method, url, json=body).status_code == 401, url
    make_user("thuong@azb.test")
    plain = login_as("thuong@azb.test")
    for method, url, body in calls:                     # đăng nhập nhưng không phải QT
        assert plain.request(method, url, json=body, headers=plain.csrf).status_code == 403, url
    assert request_row(app, "moi@azb.test")[1] == "pending"
    r = admin_client.get("/api/registrations")
    assert r.status_code == 200
    assert "password" not in r.text.lower().replace("password_confirm", "")  # không có mã băm hay mật khẩu
    item = r.json()["items"][0]
    assert item["email"] == "moi@azb.test" and item["status"] == "pending"
    assert item["department"]["name"]


# ---------- TC6 ----------

def test_tc6_approve_then_login(client, app, payload, admin_client):
    client.post(REGISTER, json=payload())
    rid = request_row(app, "moi@azb.test")[0]
    assert admin_client.post(f"/api/registrations/{rid}/approve", json={}, headers=admin_client.csrf).status_code == 200
    r = login(client, "moi@azb.test", GOOD_PASSWORD)
    assert r.status_code == 200
    assert r.json()["user"]["must_change_password"] is False         # tự đặt mật khẩu nên không bắt đổi
    me = client.get("/api/auth/me").json()
    assert me["is_admin"] is False
    with session_scope(app.state.session_factory) as db:
        user = db.scalar(select(User).where(User.email == "moi@azb.test"))
        assert db.scalar(select(func.count()).select_from(RoleAssignment).where(RoleAssignment.user_id == user.id)) == 0
        assert load_access(db, user).project_roles == {}
        assert db.scalar(select(RegistrationRequest.user_id).where(RegistrationRequest.id == rid)) == user.id
    assert request_row(app, "moi@azb.test")[1] == "approved"


def test_tc6_reject_blocks_and_reports_reason(client, app, payload, admin_client):
    client.post(REGISTER, json=payload())
    rid = request_row(app, "moi@azb.test")[0]
    r = admin_client.post(f"/api/registrations/{rid}/reject", json={"reason": "Khong co trong danh sach"},
                          headers=admin_client.csrf)
    assert r.status_code == 200
    r = login(client, "moi@azb.test", GOOD_PASSWORD)
    assert r.status_code == 403 and r.json()["code"] == "registration_rejected"
    with session_scope(app.state.session_factory) as db:
        assert db.scalar(select(User).where(User.email == "moi@azb.test")) is None


def test_tc6_wrong_password_does_not_leak_status(client, app, payload):
    client.post(REGISTER, json=payload())
    wrong = login(client, "moi@azb.test", "Sai-mat-khau-999")
    stranger = login(client, "la.hoac@azb.test", "Sai-mat-khau-999")
    assert wrong.status_code == stranger.status_code == 401
    assert wrong.json() == stranger.json() and wrong.json()["code"] == "invalid_credentials"


def test_double_approve_second_gets_409(client, app, payload, admin_client):
    client.post(REGISTER, json=payload())
    rid = request_row(app, "moi@azb.test")[0]
    assert admin_client.post(f"/api/registrations/{rid}/approve", json={}, headers=admin_client.csrf).status_code == 200
    r = admin_client.post(f"/api/registrations/{rid}/approve", json={}, headers=admin_client.csrf)
    assert r.status_code == 409 and r.json()["code"] == "registration_decided"
    r = admin_client.post(f"/api/registrations/{rid}/reject", json={}, headers=admin_client.csrf)
    assert r.status_code == 409
    assert count(app, User) == 2   # quản trị viên + người vừa duyệt


def test_approve_when_email_created_elsewhere(client, app, payload, admin_client, make_user):
    client.post(REGISTER, json=payload())
    rid = request_row(app, "moi@azb.test")[0]
    make_user("moi@azb.test")       # QT tạo tay hoặc lệnh dòng lệnh tạo trước khi duyệt
    r = admin_client.post(f"/api/registrations/{rid}/approve", json={}, headers=admin_client.csrf)
    assert r.status_code == 409 and r.json()["code"] == "email_taken"
    assert request_row(app, "moi@azb.test")[1] == "pending"


def test_list_filters_and_search(client, app, payload, admin_client):
    for i, name in enumerate(["An", "Binh", "Chi"]):
        client.post(REGISTER, json=payload(email=f"u{i}@azb.test", full_name=name))
    rid = request_row(app, "u1@azb.test")[0]
    admin_client.post(f"/api/registrations/{rid}/approve", json={}, headers=admin_client.csrf)
    pending = admin_client.get("/api/registrations").json()
    assert [i["email"] for i in pending["items"]] == ["u0@azb.test", "u2@azb.test"]   # cũ nhất lên đầu
    approved = admin_client.get("/api/registrations?status=approved").json()
    assert approved["total"] == 1
    found = admin_client.get("/api/registrations?status=pending&q=chi").json()
    assert [i["email"] for i in found["items"]] == ["u2@azb.test"]
    assert admin_client.get("/api/registrations?status=bad").status_code == 422


# ---------- TC7 ----------

def test_tc7_audit_entries_no_password(client, app, payload, admin_client):
    secret = "Bi-mat-khong-duoc-lo-77"
    client.post(REGISTER, json=payload(email="a1@azb.test", password=secret, password_confirm=secret))
    client.post(REGISTER, json=payload(email="a2@azb.test", password=secret, password_confirm=secret))
    client.post(REGISTER, json=payload(email="a2@azb.test", password=secret, password_confirm=secret))   # trùng
    a1, a2 = request_row(app, "a1@azb.test")[0], request_row(app, "a2@azb.test")[0]
    admin_client.post(f"/api/registrations/{a1}/approve", json={}, headers=admin_client.csrf)
    admin_client.post(f"/api/registrations/{a2}/reject", json={"reason": "Khong ro"}, headers=admin_client.csrf)
    with session_scope(app.state.session_factory) as db:
        actions = set(db.scalars(select(AuditLog.action)).all())
        assert {"registration.submit", "registration.duplicate", "registration.approve",
                "registration.reject"} <= actions
        blob = "".join(" ".join(str(v) for v in (e.before_json, e.after_json, e.summary, e.email_snapshot))
                       for e in db.scalars(select(AuditLog)))
        assert secret not in blob and "scrypt" not in blob
        approve = db.scalar(select(AuditLog).where(AuditLog.action == "registration.approve"))
        assert approve.user_id is not None and "a1@azb.test" in (approve.after_json or "")


# ---------- TC8 ----------

def test_tc8_rate_limit_per_ip(client, app, payload, fake_clock):
    for i in range(5):
        # lần lỗi (sai tên miền) cũng được đếm
        email = f"u{i}@azb.test" if i % 2 == 0 else f"u{i}@ngoai.com"
        client.post(REGISTER, json=payload(email=email))
    r = client.post(REGISTER, json=payload(email="u9@azb.test"))
    assert r.status_code == 429 and r.json()["code"] == "register_rate_limited"
    assert request_row(app, "u9@azb.test") is None
    fake_clock.advance(minutes=61)
    assert client.post(REGISTER, json=payload(email="u9@azb.test")).status_code == 200


def test_tc8_other_ip_not_affected(app):
    with session_scope(app.state.session_factory) as db:
        for _ in range(5):
            rate_limit.check_and_record(db, "10.0.0.1", 5)
        with pytest.raises(AppError) as exc:
            rate_limit.check_and_record(db, "10.0.0.1", 5)
        assert exc.value.status == 429
        rate_limit.check_and_record(db, "10.0.0.2", 5)          # địa chỉ khác vẫn được
        rate_limit.check_and_record(db, None, 5)                # không rõ địa chỉ vẫn đếm được


def test_old_attempts_are_purged(app, fake_clock):
    with session_scope(app.state.session_factory) as db:
        rate_limit.check_and_record(db, "10.0.0.1", 5)
    fake_clock.advance(hours=25)
    with session_scope(app.state.session_factory) as db:
        rate_limit.check_and_record(db, "10.0.0.2", 5)
    assert count(app, RegistrationAttempt) == 1


# ---------- công tắc, tuỳ chọn công khai ----------

def test_register_disabled_returns_404(settings, payload):
    from backend.app import create_app
    off = load_settings({"CCM_DATABASE_URL": settings.database_url, "CCM_SELF_REGISTER": "0"})
    with TestClient(create_app(off, frontend_dir=None)) as c:
        assert c.post(REGISTER, json={}).status_code == 404
        assert c.get("/api/auth/register/options").status_code == 404


def test_options_exposes_only_id_and_name(client):
    r = client.get("/api/auth/register/options")
    assert r.status_code == 200
    data = r.json()
    assert data["enabled"] is True and data["domain"] == "azb.test" and data["password_min_length"] == 10
    assert len(data["departments"]) == 8
    assert all(set(d) == {"id", "name"} for d in data["departments"])


# ---------- T908 Việc chờ tôi ----------

def test_inbox_provider_only_for_admin(client, app, payload, admin_client, make_user, login_as):
    client.post(REGISTER, json=payload(email="u1@azb.test", full_name="Nguoi Mot"))
    client.post(REGISTER, json=payload(email="u2@azb.test", full_name="Nguoi Hai"))
    items = admin_client.get("/api/inbox").json()["items"]
    assert [i["kind"] for i in items] == ["registration", "registration"]
    assert "Nguoi Mot" in items[0]["title"] and items[0]["link"] == "/quan-tri/yeu-cau-dang-ky"
    make_user("thuong@azb.test")
    assert login_as("thuong@azb.test").get("/api/inbox").json()["items"] == []
    rid = request_row(app, "u1@azb.test")[0]
    admin_client.post(f"/api/registrations/{rid}/approve", json={}, headers=admin_client.csrf)
    assert len(admin_client.get("/api/inbox").json()["items"]) == 1
