"""Quản lý người dùng, phòng ban, vai trò (spec 001: TC6, TC10, TC17; spec 000: TC-G12)."""
from sqlalchemy import select

from backend.db import session_scope
from backend.models import User
from tests.conftest import GOOD_PASSWORD, login


def assert_no_secrets(response):
    assert "password_hash" not in response.text and "scrypt$" not in response.text


def make_admin(make_user, grant, email="admin@azb.test"):
    uid = make_user(email)
    grant(uid, "QT")
    return uid


# ---------- TC6 ----------

def test_tc6_admin_creates_user_with_one_time_temp_password(app, make_user, grant, login_as, client):
    make_admin(make_user, grant)
    admin = login_as("admin@azb.test")
    r = admin.post("/api/users", headers=admin.csrf,
                   json={"email": "  Moi.Vao@AZB.test ", "full_name": " Nguyen Van Moi ", "department_ids": []})
    assert r.status_code == 200, r.text
    body = r.json()
    temp = body["temp_password"]
    assert len(temp) == 14 and body["user"]["email"] == "moi.vao@azb.test"
    assert body["user"]["full_name"] == "Nguyen Van Moi" and body["user"]["must_change_password"] is True
    assert_no_secrets(r)
    with session_scope(app.state.session_factory) as db:
        stored = db.scalar(select(User).where(User.email == "moi.vao@azb.test"))
        assert stored.password_hash != temp and temp not in stored.password_hash  # DB không giữ bản gốc
    # Người mới đăng nhập được bằng mật khẩu tạm và bị buộc đổi.
    first = login(client, "moi.vao@azb.test", temp)
    assert first.status_code == 200 and first.json()["user"]["must_change_password"] is True


def test_tc6_non_admin_is_forbidden_and_anonymous_is_unauthorized(make_user, make_project, grant, login_as, client):
    p1 = make_project()
    qs = make_user("qs@azb.test")
    grant(qs, "QS", p1)
    c = login_as("qs@azb.test")
    for method, path, body in [("get", "/api/users", None), ("post", "/api/users", {"email": "x@azb.test", "full_name": "X"}),
                               ("patch", f"/api/users/{qs}", {"full_name": "Y"}),
                               ("post", f"/api/users/{qs}/reset-password", None),
                               ("post", f"/api/users/{qs}/deactivate", None),
                               ("get", f"/api/users/{qs}/roles", None),
                               ("post", f"/api/users/{qs}/roles", {"role": "QT"}),
                               ("post", "/api/departments", {"code": "ABC", "name": "X"})]:
        r = getattr(c, method)(path, headers=c.csrf, **({"json": body} if body is not None else {}))
        assert r.status_code == 403, (method, path, r.status_code)
        assert r.json()["code"] == "forbidden"
    assert client.get("/api/users").status_code == 401
    # Người thường đọc được danh sách phòng ban (để hiển thị) nhưng không sửa được.
    assert c.get("/api/departments").status_code == 200


def test_tc6_no_api_returns_password_hash(app, make_user, grant, login_as):
    make_admin(make_user, grant)
    uid = make_user("nv@azb.test")
    c = login_as("admin@azb.test")
    for path in ("/api/users", f"/api/users/{uid}/roles", "/api/departments", "/api/auth/me"):
        assert_no_secrets(c.get(path))
    assert_no_secrets(c.post(f"/api/users/{uid}/reset-password", headers=c.csrf))
    assert_no_secrets(c.patch(f"/api/users/{uid}", headers=c.csrf, json={"full_name": "Doi Ten"}))


def test_tc6_email_rules(make_user, grant, login_as):
    make_admin(make_user, grant)
    make_user("co.san@azb.test")
    c = login_as("admin@azb.test")
    bad = c.post("/api/users", headers=c.csrf, json={"email": "khong-hop-le", "full_name": "A"})
    assert bad.status_code == 422 and bad.json()["code"] == "email_invalid"
    dup = c.post("/api/users", headers=c.csrf, json={"email": "CO.SAN@azb.test", "full_name": "A"})
    assert dup.status_code == 409 and dup.json()["code"] == "email_taken"
    blank = c.post("/api/users", headers=c.csrf, json={"email": "a@azb.test", "full_name": "   "})
    assert blank.status_code == 422


def test_tc6_reset_password_makes_old_password_and_sessions_useless(app, make_user, grant, login_as, client):
    make_admin(make_user, grant)
    uid = make_user("nv@azb.test", GOOD_PASSWORD)
    c_user = login_as("nv@azb.test")
    c_admin = login_as("admin@azb.test")
    r = c_admin.post(f"/api/users/{uid}/reset-password", headers=c_admin.csrf)
    assert r.status_code == 200
    temp = r.json()["temp_password"]
    assert c_user.get("/api/auth/me").status_code == 401           # phiên cũ bị thu hồi
    assert login(client, "nv@azb.test", GOOD_PASSWORD).status_code == 401
    again = login(client, "nv@azb.test", temp)
    assert again.status_code == 200 and again.json()["user"]["must_change_password"] is True


def test_tc6_grant_role_rules(make_user, make_project, grant, login_as):
    make_admin(make_user, grant)
    p1 = make_project("P1", "A")
    uid = make_user("nv@azb.test")
    c = login_as("admin@azb.test")
    url = f"/api/users/{uid}/roles"
    ok = c.post(url, headers=c.csrf, json={"role": "QS", "project_id": p1})
    assert ok.status_code == 200 and ok.json()["user"]["roles"][0]["project_code"] == "P1"
    assert c.post(url, headers=c.csrf, json={"role": "QS", "project_id": p1}).status_code == 409      # trùng
    assert c.post(url, headers=c.csrf, json={"role": "ABC", "project_id": p1}).json()["code"] == "invalid_role"
    assert c.post(url, headers=c.csrf, json={"role": "PM"}).json()["code"] == "project_required"
    assert c.post(url, headers=c.csrf, json={"role": "QT", "project_id": p1}).json()["code"] == "project_forbidden"
    assert c.post(url, headers=c.csrf, json={"role": "PM", "project_id": 99999}).status_code == 404
    assert c.post(url, headers=c.csrf, json={"role": "QT"}).status_code == 200                        # QT toàn hệ thống


def test_role_catalog_for_the_ui(make_user, login_as, client):
    make_user("a@azb.test")
    items = login_as("a@azb.test").get("/api/roles").json()["items"]
    assert [i["code"] for i in items] == ["QT", "DT", "QS", "CHT", "PM", "TP", "NV", "KT", "MH", "CT", "TGD", "GS", "TK", "CTDA"]
    assert {i["code"] for i in items if i["system"]} == {"QT"}     # chỉ QT là vai trò toàn hệ thống
    assert client.get("/api/roles").status_code == 401


def test_tc6_departments_admin(make_user, grant, login_as):
    make_admin(make_user, grant)
    c = login_as("admin@azb.test")
    codes = [d["code"] for d in c.get("/api/departments").json()["items"]]
    assert codes[:3] == ["VT", "CCM", "HSSE"] and len(codes) == 8
    created = c.post("/api/departments", headers=c.csrf, json={"code": "an_toan", "name": "Phong An toan"})
    assert created.status_code == 200 and created.json()["department"]["code"] == "AN_TOAN"
    assert c.post("/api/departments", headers=c.csrf, json={"code": "VT", "name": "Trung"}).status_code == 409
    assert c.post("/api/departments", headers=c.csrf, json={"code": "!!", "name": "Sai"}).status_code == 422
    dept = created.json()["department"]
    upd = c.patch(f"/api/departments/{dept['id']}", headers=c.csrf,
                  json={"name": "Phong ATLD", "is_active": False, "version": dept["version"]})
    assert upd.status_code == 200 and upd.json()["department"]["is_active"] is False
    # Ngừng dùng thì không gán cho người dùng mới được.
    uid = make_user("nv@azb.test")
    bad = c.patch(f"/api/users/{uid}", headers=c.csrf, json={"department_ids": [dept["id"]]})
    assert bad.status_code == 422 and bad.json()["code"] == "department_invalid"


def test_tc6_user_departments_sync(make_user, grant, login_as):
    make_admin(make_user, grant)
    uid = make_user("nv@azb.test")
    c = login_as("admin@azb.test")
    depts = {d["code"]: d["id"] for d in c.get("/api/departments").json()["items"]}
    r = c.patch(f"/api/users/{uid}", headers=c.csrf, json={"department_ids": [depts["VT"], depts["CCM"]]})
    assert sorted(d["code"] for d in r.json()["user"]["departments"]) == ["CCM", "VT"]
    r = c.patch(f"/api/users/{uid}", headers=c.csrf, json={"department_ids": [depts["VT"]]})
    assert [d["code"] for d in r.json()["user"]["departments"]] == ["VT"]
    r = c.patch(f"/api/users/{uid}", headers=c.csrf, json={"department_ids": [depts["CCM"], depts["VT"]]})
    assert sorted(d["code"] for d in r.json()["user"]["departments"]) == ["CCM", "VT"]  # thêm lại sau khi bỏ


def test_list_users_search_and_paging(make_user, grant, login_as):
    make_admin(make_user, grant)
    for i in range(5):
        make_user(f"nv{i}@azb.test", full_name=f"Nhan Vien {i}")
    c = login_as("admin@azb.test")
    page = c.get("/api/users?page_size=2&page=1").json()
    assert page["total"] == 6 and len(page["items"]) == 2 and page["page_size"] == 2
    assert c.get("/api/users?q=nv3").json()["total"] == 1
    assert c.get("/api/users?q=%25").json()["total"] == 0  # ký tự % không phải ký tự đại diện
    assert c.get("/api/users?page_size=999").status_code == 422  # vượt giới hạn 200


# ---------- TC-G12 ở mức API ----------

def test_optimistic_locking_on_user_update(make_user, grant, login_as):
    make_admin(make_user, grant)
    uid = make_user("nv@azb.test", full_name="Goc")
    c = login_as("admin@azb.test")
    version = next(u for u in c.get("/api/users").json()["items"] if u["id"] == uid)["version"]
    first = c.patch(f"/api/users/{uid}", headers=c.csrf, json={"full_name": "Nguoi 1", "version": version})
    assert first.status_code == 200
    second = c.patch(f"/api/users/{uid}", headers=c.csrf, json={"full_name": "Nguoi 2", "version": version})
    assert second.status_code == 409 and "Người khác vừa sửa" in second.json()["message"]
    now = next(u for u in c.get("/api/users").json()["items"] if u["id"] == uid)
    assert now["full_name"] == "Nguoi 1"  # bản của người lưu trước không bị ghi đè


# ---------- TC10 ----------

def test_tc10_deactivate_keeps_data_and_names(make_user, make_project, grant, login_as, client):
    make_admin(make_user, grant)
    p1 = make_project("P1", "A")
    uid = make_user("nv@azb.test", full_name="Tran Thi B")
    grant(uid, "QS", p1)
    c_user = login_as("nv@azb.test")
    c = login_as("admin@azb.test")

    r = c.post(f"/api/users/{uid}/deactivate", headers=c.csrf)
    assert r.status_code == 200 and r.json()["user"]["is_active"] is False
    assert c_user.get("/api/auth/me").status_code == 401                 # phiên đang mở mất hiệu lực ngay
    assert login(client, "nv@azb.test", GOOD_PASSWORD).status_code == 401  # không đăng nhập được
    kept = next(u for u in c.get("/api/users").json()["items"] if u["id"] == uid)
    assert kept["full_name"] == "Tran Thi B" and kept["roles"][0]["role"] == "QS"  # dữ liệu và tên còn nguyên

    assert c.post(f"/api/users/{uid}/activate", headers=c.csrf).status_code == 200
    assert login(client, "nv@azb.test", GOOD_PASSWORD).status_code == 200


# ---------- TC17 ----------

def test_tc17_cannot_remove_last_admin(make_user, grant, login_as):
    first = make_admin(make_user, grant)
    c = login_as("admin@azb.test")
    deny = c.post(f"/api/users/{first}/deactivate", headers=c.csrf)
    assert deny.status_code == 409 and deny.json()["code"] == "last_admin"
    assert "một người khác" in deny.json()["how_to_fix"]
    roles = c.get(f"/api/users/{first}/roles").json()["roles"]
    deny2 = c.post(f"/api/users/{first}/roles/{roles[0]['id']}/revoke", headers=c.csrf)
    assert deny2.status_code == 409 and deny2.json()["code"] == "last_admin"

    second = make_admin(make_user, grant, "admin2@azb.test")
    assert c.post(f"/api/users/{second}/deactivate", headers=c.csrf).status_code == 200   # còn một QT khác
    # QT đã vô hiệu không được tính: người đầu tiên lại là QT hoạt động cuối cùng.
    assert c.post(f"/api/users/{first}/deactivate", headers=c.csrf).status_code == 409
    assert c.post(f"/api/users/{second}/activate", headers=c.csrf).status_code == 200
    assert c.post(f"/api/users/{first}/roles/{roles[0]['id']}/revoke", headers=c.csrf).status_code == 200
