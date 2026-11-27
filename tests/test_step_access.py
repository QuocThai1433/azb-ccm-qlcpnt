"""Thanh bước B0–B7 theo vai trò (27/11/2026): API dự án trả `step_access` cho từng bước B0–B7."""
import pytest

from backend.services.projects import STEP_ACTIONS


def _access_of(role, make_user, make_project, grant, login_as):
    pid = make_project()
    email = f"{role.lower()}@azb.test"
    uid = make_user(email)
    grant(uid, role, None if role == "QT" else pid)   # QT là vai trò toàn hệ thống
    c = login_as(email)
    r = c.get(f"/api/projects/{pid}")
    assert r.status_code == 200
    # Thanh bên đọc từ danh sách dự án, trang dự án đọc từ chi tiết: hai nơi phải trả cùng một kết quả.
    listed = next(p for p in c.get("/api/projects").json()["items"] if p["id"] == pid)
    assert listed["step_access"] == r.json()["project"]["step_access"]
    return r.json()["project"]["step_access"]


@pytest.mark.parametrize("role, edit_steps", [
    ("DT", {"B0"}),                       # dự thầu chỉ lập hồ sơ bàn giao
    ("CT", {"B3"}),                       # công trường chỉ nhập thực tế
    ("PM", {"B0", "B1", "B2", "B4", "B5", "B6", "B7"}),   # PM/SM nhận bàn giao, duyệt, đóng NCR; không nhập thực tế
])
def test_step_access_by_role(role, edit_steps, make_user, make_project, grant, login_as):
    got = _access_of(role, make_user, make_project, grant, login_as)
    assert set(got) == set(STEP_ACTIONS)
    assert {code for code, level in got.items() if level == "edit"} == edit_steps
    assert set(got.values()) <= {"edit", "view"}   # bước chỉ xem vẫn có mặt, không bị ẩn


def test_admin_edits_every_step(make_user, make_project, grant, login_as):
    got = _access_of("QT", make_user, make_project, grant, login_as)
    assert set(got.values()) == {"edit"}
