"""Phân quyền (spec 001: TC7, TC8, TC9; spec 000 mục 7)."""
import pytest

from backend import permissions as P
from backend import roles as R
from backend.permissions import Access, PERMISSIONS, can, can_access_code, get_scope


def fs(*items):
    return frozenset(items)


# ---------- bảng quyền khớp spec 000 mục 7 ----------

# (phạm vi, vai trò được phép, có dấu * theo code của phòng, vai trò chỉ được nếu thuộc phòng CCM)
EXPECTED = {
    "users.manage": ("system", {"QT"}, False, set()),
    "projects.create": ("system", {"QT"}, False, set()),
    "projects.edit": ("project", {"QT", "PM"}, False, set()),
    "catalog.edit": ("system", {"QT"}, False, {"TP", "NV"}),
    "codes.edit": ("project", {"QT", "QS"}, False, {"TP", "NV"}),
    "b0.edit": ("project", {"DT"}, False, set()),
    "b0.accept": ("project", {"PM"}, False, set()),
    "b1.draft": ("project", {"QS"}, False, set()),
    "b1.confirm": ("project", {"TP"}, True, set()),
    "b1.approve_pm": ("project", {"PM"}, False, set()),
    "b1.approve_final": ("project", {"TGD"}, False, set()),
    "b5.draft": ("project", {"QS"}, False, set()),
    "b5.approve_pm": ("project", {"PM"}, False, set()),
    "b5.approve_final": ("project", {"TGD"}, False, set()),
    "b7.draft": ("project", {"QS", "KT"}, False, set()),
    "b7.approve_pm": ("project", {"PM"}, False, set()),
    "b7.approve_final": ("project", {"TGD"}, False, set()),
    "b2.edit": ("project", {"QS", "CHT", "PM"}, False, set()),
    "b2.approve": ("project", {"PM", "TGD"}, False, set()),
    "b3.enter": ("project", {"CT", "KT", "MH", "CHT", "QS"}, True, set()),
    "b3.import": ("project", {"KT", "QS"}, False, set()),
    "b3.verify": ("project", {"TP", "NV"}, True, set()),
    "period.close": ("project", {"QS"}, False, set()),
    "reports.view": ("project", {"QS", "PM", "CHT", "TP", "NV", "TGD"}, True, set()),
    "ncr.explain": ("project", {"TP", "NV"}, True, set()),
    "ncr.close": ("project", {"PM"}, False, set()),
    "contract_value.view": ("project", {"DT", "QS", "PM", "TGD"}, False, {"TP", "NV"}),
    "profit.view": ("project", {"QS", "PM", "TGD"}, False, {"TP", "NV"}),
    "cashflow.view": ("project", {"QS", "PM", "TGD"}, False, {"TP", "NV"}),   # spec 023
    "cashflow.edit": ("project", {"QS", "PM"}, False, set()),
    "audit.view": ("project", {"QT", "PM"}, False, set()),
    "library.view": ("system", {"QT"}, False, set()),     # + CCM và mọi người có vai trò (cờ riêng, test_012)
    "library.edit": ("system", {"QT"}, False, set()),     # + CCM và DT ở bất kỳ dự án (cờ riêng, test_012)
    "qltc.view": ("system", {"QT"}, False, set()),        # + CCM và mọi người có vai trò (cờ riêng, test_013)
    "qltc.edit": ("system", {"QT"}, False, set()),        # + CCM và QS ở bất kỳ dự án (cờ riêng, test_013)
    "approval.config": ("system", {"QT"}, False, set()),  # + CCM (cờ riêng, test_013)
    "khkk.view": ("project", {"QS", "CHT", "PM", "TGD", "GS", "TK", "CTDA"}, False, {"TP", "NV"}),
    "khkk.edit": ("project", {"CTDA", "QS", "CHT"}, False, set()),
    "khkk.submit": ("project", {"CHT", "CTDA"}, False, set()),
    "khkk.attach": ("project", set(), False, {"TP", "NV"}),
    "contract.view": ("project", {"QS", "CHT", "PM", "TGD", "GS", "TK", "CTDA", "TP", "NV"}, False, set()),
    "contract.edit": ("project", {"QS", "CHT", "CTDA", "TP", "NV"}, False, set()),
    "contract.submit": ("project", {"QS", "CHT", "CTDA"}, False, set()),
    "contract.attach": ("project", set(), False, {"TP", "NV"}),
    "payment.view": ("project", {"QS", "CHT", "PM", "TGD", "GS", "TK", "CTDA", "TP", "NV", "KT", "MH"}, False, set()),
    "payment.edit": ("project", {"QS", "CHT", "CTDA", "GS", "TK", "TP", "NV"}, False, set()),
    "payment.submit": ("project", {"QS", "CTDA", "NV"}, False, set()),
    "payment.mh": ("project", {"MH"}, False, set()),
}


def test_permission_table_matches_spec_000():
    assert set(PERMISSIONS) == set(EXPECTED), "Có hành động thừa hoặc thiếu so với spec 000 mục 7"
    for action, (scope, roles, code_scoped, ccm_only) in EXPECTED.items():
        perm = PERMISSIONS[action]
        assert perm.scope == scope, action
        assert set(perm.roles) == roles, action
        assert perm.code_scoped == code_scoped, action
        assert set(perm.ccm_only_roles) == ccm_only, action


def test_all_roles_in_table_exist():
    used = set().union(*(set(p.roles) | set(p.ccm_only_roles) for p in PERMISSIONS.values()))
    assert used <= set(R.ROLE_NAMES)


# ---------- TC8: phạm vi theo phòng (hàm thuần) ----------

VT_ID, CCM_ID, HSSE_ID = 1, 2, 3


def access(roles_by_project=None, system=(), dept_ids=(), dept_codes=()):
    return Access(user_id=1, system_roles=fs(*system),
                  project_roles={k: fs(*v) for k, v in (roles_by_project or {}).items()},
                  department_ids=fs(*dept_ids), department_codes=fs(*dept_codes))


def test_tc8_department_scope_logic():
    vt_head = access({7: {"TP"}}, dept_ids={VT_ID}, dept_codes={"VT"})
    scope = get_scope(vt_head, 7)
    assert scope.all_codes is False
    assert can_access_code(scope, {VT_ID})            # code gắn với P.VT: thấy
    assert not can_access_code(scope, {HSSE_ID})      # code của P.HSSE: không thấy
    assert not can_access_code(scope, {CCM_ID})
    assert can_access_code(scope, {HSSE_ID, VT_ID})   # code có nhiều phòng phụ trách, trong đó có VT

    ccm_staff = access({7: {"NV"}}, dept_ids={CCM_ID}, dept_codes={"CCM"})
    assert get_scope(ccm_staff, 7).all_codes is True  # P.CCM thấy mọi code
    for role in ("QS", "PM", "CHT", "TGD", "DT", "KT", "MH"):     # DT, KT, MH thấy cả cây mã (spec 002 A2, Q17)
        assert get_scope(access({7: {role}}), 7).all_codes is True, role
    for role in ("CT", "TP", "NV"):                                # chỉ thấy code của phòng mình
        assert get_scope(access({7: {role}}, dept_ids={VT_ID}, dept_codes={"VT"}), 7).all_codes is False, role
    assert get_scope(access(system={"QT"}), 7).all_codes is True
    assert get_scope(access({7: {"CT"}}, dept_ids={VT_ID}, dept_codes={"VT"}), 7).all_codes is False


def test_tc8_roles_apply_only_in_their_project():
    a = access({7: {"PM"}})
    assert can(a, "b0.accept", 7)
    assert not can(a, "b0.accept", 8)  # vai trò ở dự án 7 không có tác dụng ở dự án 8
    assert not can(a, "b1.approve_final", 7)


def test_tc8_ccm_only_permissions():
    ccm_np = access({7: {"NV"}}, dept_ids={CCM_ID}, dept_codes={"CCM"})
    vt_np = access({7: {"NV"}}, dept_ids={VT_ID}, dept_codes={"VT"})
    assert can(ccm_np, "codes.edit", 7) and can(ccm_np, "profit.view", 7)
    assert not can(vt_np, "codes.edit", 7) and not can(vt_np, "profit.view", 7)
    assert can(access(system={"QT"}), "codes.edit", 7)
    assert not can(access({7: {"DT"}}), "profit.view", 7)   # dự thầu thấy giá trị hợp đồng nhưng không thấy lãi
    assert can(access({7: {"DT"}}), "contract_value.view", 7)


def test_system_permissions_ignore_project_roles():
    assert not can(access({7: {"PM"}}), "users.manage")
    assert can(access(system={"QT"}), "users.manage")


def test_admin_has_every_permission():
    """QT làm được mọi hành động ở mọi dự án (lão đại quyết 26/11/2026); người không phải QT thì không."""
    qt = access(system={"QT"})
    for action, perm in PERMISSIONS.items():
        assert can(qt, action, None if perm.scope == "system" else 7), action
    assert not can(access({7: {"CT"}}), "period.close", 7)


def test_project_permission_needs_project_id():
    with pytest.raises(ValueError):
        can(access(system={"QT"}), "projects.edit")


# ---------- TC7 và TC9: tích hợp qua API ----------

def test_tc7_project_not_visible_without_assignment(make_user, make_project, grant, login_as):
    p1, p2 = make_project("P1", "Cong trinh A"), make_project("P2", "Cong trinh B")
    qs = make_user("qs@azb.test")
    grant(qs, "QS", p1)
    make_user("khac@azb.test")
    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    c_qs, c_other, c_admin = login_as("qs@azb.test"), login_as("khac@azb.test"), login_as("admin@azb.test")

    assert [p["code"] for p in c_qs.get("/api/projects").json()["items"]] == ["P1"]
    assert c_other.get("/api/projects").json()["items"] == []
    assert [p["code"] for p in c_admin.get("/api/projects").json()["items"]] == ["P1", "P2"]  # QT thấy tất cả

    # Tìm kiếm cũng không lộ dự án ngoài phạm vi.
    assert c_other.get("/api/projects?q=Cong").json()["total"] == 0
    assert [p["code"] for p in c_qs.get("/api/projects?q=Cong").json()["items"]] == ["P1"]
    assert c_qs.get("/api/projects?q=P2").json()["items"] == []

    # Gọi thẳng id: dự án ngoài phạm vi trả 404 y hệt dự án không tồn tại (không lộ có hay không).
    hidden, missing = c_other.get(f"/api/projects/{p1}"), c_other.get("/api/projects/99999")
    assert hidden.status_code == missing.status_code == 404 and hidden.json() == missing.json()
    assert c_qs.get(f"/api/projects/{p2}").status_code == 404
    assert c_qs.get(f"/api/projects/{p1}").status_code == 200


def test_tc7_search_escapes_wildcards(make_user, make_project, grant, login_as):
    p1 = make_project("P1", "Cong trinh A")
    qs = make_user("qs@azb.test")
    grant(qs, "QS", p1)
    c = login_as("qs@azb.test")
    assert c.get("/api/projects?q=%25").json()["total"] == 0   # dấu % gõ vào là ký tự thường, không khớp mọi thứ


def test_tc9_revoke_takes_effect_next_request(make_user, make_project, grant, login_as):
    p1 = make_project("P1", "Cong trinh A")
    qs = make_user("qs@azb.test")
    grant(qs, "QS", p1)
    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    c_qs, c_admin = login_as("qs@azb.test"), login_as("admin@azb.test")
    assert c_qs.get(f"/api/projects/{p1}").status_code == 200

    roles = c_admin.get(f"/api/users/{qs}/roles").json()["roles"]
    assert [r["role"] for r in roles] == ["QS"]
    assert c_admin.post(f"/api/users/{qs}/roles/{roles[0]['id']}/revoke", headers=c_admin.csrf).status_code == 200

    # Người đó vẫn đang đăng nhập (không đăng nhập lại), yêu cầu kế tiếp đã mất quyền.
    assert c_qs.get("/api/auth/me").status_code == 200
    assert c_qs.get(f"/api/projects/{p1}").status_code == 404
    assert c_qs.get("/api/projects").json()["items"] == []

    # Gán lại thì có hiệu lực ngay.
    assert c_admin.post(f"/api/users/{qs}/roles", headers=c_admin.csrf,
                        json={"role": "QS", "project_id": p1}).status_code == 200
    assert c_qs.get(f"/api/projects/{p1}").status_code == 200
