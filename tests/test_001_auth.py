"""Đăng nhập, phiên, CSRF, đổi mật khẩu (spec 001: TC1–TC5; spec 000: TC-G2)."""
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.db import session_scope
from backend.models import LoginThrottle, UserSession
from backend.security import passwords, sessions
from tests.conftest import GOOD_PASSWORD, api_operations, login

NEW_PASSWORD = "Mat-khau-moi-manh-2"
GENERIC = "Email hoặc mật khẩu chưa đúng."


def csrf_headers(login_response) -> dict:
    return {"X-CSRF-Token": login_response.json()["csrf_token"]}


# ---------- TC1 ----------

def test_tc1_same_message_for_wrong_email_or_password(client, make_user, monkeypatch):
    make_user("a@azb.test", GOOD_PASSWORD)
    make_user("off@azb.test", GOOD_PASSWORD, active=False)

    calls = []
    real = passwords.verify_password
    monkeypatch.setattr(passwords, "verify_password", lambda p, s: (calls.append(1), real(p, s))[1])

    wrong_pw = login(client, "a@azb.test", "sai-mat-khau-1")
    wrong_pw_calls = len(calls)
    unknown = login(client, "khong-co@azb.test", GOOD_PASSWORD)
    unknown_calls = len(calls) - wrong_pw_calls
    inactive = login(client, "off@azb.test", GOOD_PASSWORD)

    assert wrong_pw.status_code == unknown.status_code == inactive.status_code == 401
    assert wrong_pw.json() == unknown.json() == inactive.json()
    assert wrong_pw.json()["message"] == GENERIC
    assert "liên hệ quản trị viên" in wrong_pw.json()["how_to_fix"]
    # Email lạ vẫn tốn đúng một lần kiểm giả, nên thời gian phản hồi không lộ email có tồn tại hay không.
    assert wrong_pw_calls == 1 and unknown_calls == 1


def test_login_success_sets_safe_cookie_and_returns_no_secrets(client, make_user):
    make_user("a@azb.test", GOOD_PASSWORD, full_name="Nguyen Van A")
    r = login(client, "  A@AZB.TEST  ", GOOD_PASSWORD)  # email được chuẩn hoá chữ thường, bỏ khoảng trắng
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["email"] == "a@azb.test" and body["csrf_token"]
    assert "password" not in r.text.lower().replace("must_change_password", "")
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    assert "secure" not in cookie  # mặc định chạy HTTP trong mạng nội bộ


def test_cookie_secure_flag_follows_setting(settings, make_user, app):
    from dataclasses import replace
    from backend.app import create_app
    secure_app = create_app(replace(settings, cookie_secure=True), frontend_dir=None)
    make_user("a@azb.test", GOOD_PASSWORD)
    with TestClient(secure_app, base_url="https://testserver") as c:
        r = login(c)
    assert "secure" in r.headers["set-cookie"].lower()


def test_session_token_is_not_stored_in_database(client, app, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    login(client)
    token = client.cookies.get("ccm_session")
    assert token
    with session_scope(app.state.session_factory) as db:
        rows = db.scalars(select(UserSession)).all()
    assert len(rows) == 1
    assert rows[0].token_hash != token and rows[0].token_hash == sessions.hash_token(token)
    assert len(rows[0].token_hash) == 64


# ---------- TC2 ----------

def test_tc2_lockout_after_5_failures_then_unlock(client, make_user, fake_clock):
    make_user("a@azb.test", GOOD_PASSWORD)
    for _ in range(5):
        assert login(client, password="sai-mat-khau-1").status_code == 401
    # Đang khoá: đúng mật khẩu cũng bị từ chối, và thông báo vẫn y hệt.
    blocked = login(client)
    assert blocked.status_code == 401 and blocked.json()["message"] == GENERIC
    fake_clock.advance(minutes=14, seconds=59)
    assert login(client).status_code == 401
    fake_clock.advance(seconds=2)
    assert login(client).status_code == 200
    # TC2 còn yêu cầu mỗi lần đều có nhật ký: kiểm ở T022 khi nhật ký thật được nối.


def test_tc2_failures_outside_window_do_not_accumulate(client, make_user, fake_clock):
    make_user("a@azb.test", GOOD_PASSWORD)
    for _ in range(4):
        login(client, password="sai-mat-khau-1")
    fake_clock.advance(minutes=16)  # cửa sổ 15 phút đã trôi qua
    assert login(client, password="sai-mat-khau-1").status_code == 401  # chỉ là lần sai thứ 1 của cửa sổ mới
    assert login(client).status_code == 200


def test_tc2_success_resets_counter(client, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    for _ in range(4):
        login(client, password="sai-mat-khau-1")
    assert login(client).status_code == 200
    for _ in range(4):
        login(client, password="sai-mat-khau-1")
    assert login(client).status_code == 200  # chưa đủ 5 lần liên tiếp nên chưa khoá


def test_tc2_unknown_email_is_throttled_too(client, app):
    for _ in range(5):
        login(client, "ma-lang@azb.test", "bat-ky-1234")
    with session_scope(app.state.session_factory) as db:
        row = db.scalar(select(LoginThrottle).where(LoginThrottle.email_key == "ma-lang@azb.test"))
    assert row is not None and row.locked_until is not None  # hành vi giống hệt email có thật


def test_me_returns_permission_flags_for_the_menu(make_user, make_project, grant, login_as):
    p1 = make_project()
    admin, pm, qs = make_user("admin@azb.test"), make_user("pm@azb.test"), make_user("qs@azb.test")
    grant(admin, "QT")
    grant(pm, "PM", p1)
    grant(qs, "QS", p1)
    flags = {e: login_as(e).get("/api/auth/me").json() for e in ("admin@azb.test", "pm@azb.test", "qs@azb.test")}
    assert (flags["admin@azb.test"]["is_admin"], flags["admin@azb.test"]["can_view_audit"]) == (True, True)
    assert (flags["pm@azb.test"]["is_admin"], flags["pm@azb.test"]["can_view_audit"]) == (False, True)   # PM/SM xem nhật ký dự án mình
    assert (flags["qs@azb.test"]["is_admin"], flags["qs@azb.test"]["can_view_audit"]) == (False, False)


# ---------- TC3 ----------

def test_tc3_forced_password_change_blocks_everything(probe_app, make_user):
    make_user("moi@azb.test", "mat-khau-tam-123", must_change=True)
    with TestClient(probe_app) as c:
        r = login(c, "moi@azb.test", "mat-khau-tam-123")
        assert r.status_code == 200 and r.json()["user"]["must_change_password"] is True
        blocked = c.get("/api/_whoami")
        assert blocked.status_code == 403 and blocked.json()["code"] == "password_change_required"
        assert c.get("/api/auth/me").status_code == 200  # các API được phép
        change = c.post("/api/auth/change-password", headers=csrf_headers(r),
                        json={"current_password": "mat-khau-tam-123", "new_password": NEW_PASSWORD})
        assert change.status_code == 200
        assert c.get("/api/_whoami").status_code == 200


def test_tc3_new_password_must_meet_policy(client, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    r = login(client)
    h = csrf_headers(r)
    for bad, hint in [("ngan1", "ít nhất 10"), ("Password@123", "quá phổ biến"), ("a@azb.test", "trùng với email"),
                      (GOOD_PASSWORD, "khác mật khẩu hiện tại")]:
        resp = client.post("/api/auth/change-password", headers=h,
                           json={"current_password": GOOD_PASSWORD, "new_password": bad})
        assert resp.status_code == 422, bad
        assert hint in resp.json()["fields"]["new_password"], (bad, resp.json())


def test_change_password_needs_correct_current_password(client, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    r = login(client)
    resp = client.post("/api/auth/change-password", headers=csrf_headers(r),
                       json={"current_password": "sai-mat-khau-1", "new_password": NEW_PASSWORD})
    assert resp.status_code == 400 and resp.json()["code"] == "wrong_current_password"


# ---------- TC4 ----------

def test_tc4_session_idle_expiry_slides_with_activity(client, make_user, fake_clock):
    make_user("a@azb.test", GOOD_PASSWORD)
    login(client)
    fake_clock.advance(minutes=59)
    assert client.get("/api/auth/me").status_code == 200   # thao tác làm mới mốc không hoạt động
    fake_clock.advance(minutes=59)
    assert client.get("/api/auth/me").status_code == 200
    fake_clock.advance(minutes=61)
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and r.json()["code"] == "unauthorized"


def test_tc4_session_absolute_expiry_after_12_hours(client, make_user, fake_clock):
    make_user("a@azb.test", GOOD_PASSWORD)
    login(client)
    for _ in range(23):  # 23 x 30 phút = 11 giờ 30 phút, luôn có thao tác nên chưa hết hạn không hoạt động
        fake_clock.advance(minutes=30)
        assert client.get("/api/auth/me").status_code == 200
    fake_clock.advance(minutes=30)  # đúng 12 giờ kể từ lúc đăng nhập
    assert client.get("/api/auth/me").status_code == 401


def test_session_settings_are_respected(settings, make_user, fake_clock):
    from dataclasses import replace
    from backend.app import create_app
    short = create_app(replace(settings, session_idle_minutes=5), frontend_dir=None)
    make_user("a@azb.test", GOOD_PASSWORD)
    with TestClient(short) as c:
        login(c)
        fake_clock.advance(minutes=6)
        assert c.get("/api/auth/me").status_code == 401


# ---------- CSRF ----------

def test_csrf_required_on_unsafe_methods(probe_app, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    with TestClient(probe_app) as c:
        r = login(c)
        assert c.get("/api/_whoami").status_code == 200  # GET không cần CSRF
        none = c.post("/api/_probe_post")
        wrong = c.post("/api/_probe_post", headers={"X-CSRF-Token": "sai"})
        right = c.post("/api/_probe_post", headers=csrf_headers(r))
    assert none.status_code == 403 and none.json()["code"] == "csrf"
    assert wrong.status_code == 403
    assert right.status_code == 200


# ---------- TC5 ----------

def test_tc5_change_password_revokes_other_sessions(app, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    with TestClient(app) as a, TestClient(app) as b:
        ra = login(a)
        login(b)
        assert b.get("/api/auth/me").status_code == 200
        resp = a.post("/api/auth/change-password", headers=csrf_headers(ra),
                      json={"current_password": GOOD_PASSWORD, "new_password": NEW_PASSWORD})
        assert resp.status_code == 200
        assert a.get("/api/auth/me").status_code == 200   # phiên vừa đổi mật khẩu vẫn dùng tiếp
        assert b.get("/api/auth/me").status_code == 401   # phiên khác bị thu hồi
        assert login(b, password=GOOD_PASSWORD).status_code == 401   # mật khẩu cũ hết hiệu lực
        assert login(b, password=NEW_PASSWORD).status_code == 200


def test_logout_revokes_session_and_clears_cookie(client, make_user):
    make_user("a@azb.test", GOOD_PASSWORD)
    r = login(client)
    out = client.post("/api/auth/logout", headers=csrf_headers(r))
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_deactivated_user_loses_access_immediately(client, app, make_user):
    uid = make_user("a@azb.test", GOOD_PASSWORD)
    login(client)
    from backend.models import User
    with session_scope(app.state.session_factory) as db:
        db.get(User, uid).is_active = False
    assert client.get("/api/auth/me").status_code == 401


# ---------- TC-G2 ----------

def test_every_api_requires_login(probe_app):
    """Duyệt mọi route /api: ngoài health và login, gọi không đăng nhập đều phải bị 401."""
    public = {("GET", "/api/health"), ("POST", "/api/auth/login"),
              ("GET", "/api/auth/register/options"), ("POST", "/api/auth/register")}   # spec 009: đăng ký công khai
    checked = 0
    with TestClient(probe_app) as c:
        for method, route_path in api_operations(probe_app):
            if (method, route_path) in public:
                continue
            path = re.sub(r"\{[^}]+\}", "1", route_path)
            kwargs = {"json": {}} if method in ("POST", "PUT", "PATCH") else {}
            r = c.request(method, path, **kwargs)
            assert r.status_code == 401, f"{method} {route_path} trả {r.status_code}, đáng lẽ 401"
            checked += 1
    assert checked >= 5
