"""Việc chờ tôi (spec 001: TC14; spec 000: R13, R14)."""
from datetime import timedelta

import pytest

from backend import clock
from backend.services.inbox import InboxItem


@pytest.fixture()
def world(make_user, make_project, grant, put_in_department, dept_id, inbox_providers, fake_clock):
    p1, p2 = make_project("P1", "A"), make_project("P2", "B")
    tp = make_user("tp.vt@azb.test")
    grant(tp, "TP", p1)
    vt_id = put_in_department(tp, "VT")
    hsse_id = dept_id("HSSE")  # việc của phòng HSSE không thuộc phạm vi của trưởng phòng VT
    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    make_user("tron@azb.test")  # không có vai trò nào

    now = clock.now()

    def provider(db, access, user):
        return [
            InboxItem("rev_confirm", "Xác nhận phần code 30 của Rev01", now - timedelta(days=3), "#/p1/rev",
                      project_id=p1, from_name="QS A", code_department_ids=frozenset({vt_id})),
            InboxItem("rev_confirm", "Xác nhận phần code 10 của Rev01", now - timedelta(days=2), "#/p1/rev",
                      project_id=p1, code_department_ids=frozenset({hsse_id})),
            InboxItem("ncr", "NCR của dự án khác", now - timedelta(days=5), "#/p2/ncr", project_id=p2),
            InboxItem("password", "Việc riêng của người dùng", now - timedelta(days=1), "#/tai-khoan"),
            InboxItem("rev_approve", "Rev01 chờ duyệt", now - timedelta(days=4), "#/p1/rev", project_id=p1),
        ]

    inbox_providers.register_provider("fake", provider)
    return dict(p1=p1, p2=p2)


def test_tc14_only_permitted_items_count_matches(world, login_as):
    tp = login_as("tp.vt@azb.test")
    data = tp.get("/api/inbox").json()
    titles = [i["title"] for i in data["items"]]
    # Thấy: việc code của P.VT, việc không giới hạn code trong dự án mình, việc riêng.
    # Không thấy: code của phòng khác, dự án mình không có vai trò.
    assert titles == ["Rev01 chờ duyệt", "Xác nhận phần code 30 của Rev01", "Việc riêng của người dùng"]
    assert data["count"] == len(data["items"]) == 3
    assert tp.get("/api/inbox/count").json() == {"count": 3}   # số trên menu khớp số dòng
    first = data["items"][0]
    assert first["link"] == "#/p1/rev" and first["project_code"] == "P1" and first["since"]


def test_tc14_sorted_oldest_first_and_links_present(world, login_as):
    tp = login_as("tp.vt@azb.test")
    sinces = [i["since"] for i in tp.get("/api/inbox").json()["items"]]
    assert sinces == sorted(sinces)


def test_tc14_admin_sees_all_projects_others_see_only_own(world, login_as):
    assert login_as("admin@azb.test").get("/api/inbox/count").json()["count"] == 5
    tron = login_as("tron@azb.test")
    assert [i["title"] for i in tron.get("/api/inbox").json()["items"]] == ["Việc riêng của người dùng"]


def test_tc14_requires_login(client):
    assert client.get("/api/inbox").status_code == 401
    assert client.get("/api/inbox/count").status_code == 401


def test_tc14_empty_inbox(login_as, make_user, inbox_providers):
    make_user("a@azb.test")
    c = login_as("a@azb.test")
    assert c.get("/api/inbox").json() == {"items": [], "count": 0}
