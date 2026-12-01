"""013: bộ máy quy trình duyệt (TC3–TC8, phần nhật ký của TC12)."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from backend import clock
from backend.db import session_scope
from backend.errors import AppError
from backend.models import ApprovalInstance, ApprovalProcess, AuditLog, User
from backend.services import approval

DOC = "TT"


def uid(app, name):
    with session_scope(app.state.session_factory) as db:
        return db.scalar(select(User.id).where(User.email == f"{name}@azb.test"))


def process_id(app, code="XD-TT"):
    with session_scope(app.state.session_factory) as db:
        return db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == code))


def send(biz, who="qs", doc_id=1, code="XD-TT", assignees=None, project=True):
    """Gửi duyệt như một tính năng 014–018 sẽ làm (gọi dịch vụ)."""
    with session_scope(biz.app.state.session_factory) as db:
        actor = db.scalar(select(User).where(User.email == f"{who}@azb.test"))
        pid = db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == code))
        inst = approval.start(db, actor, doc_type=DOC, doc_id=doc_id, doc_label=f"TT-{doc_id:03d}",
                              project_id=biz.pid if project else None, process_id=pid, assignees=assignees)
        return inst.id


def decide(c, inst, decision="DUYET", comment=None, expect=200):
    r = c.post(f"/api/approval/instances/{inst}/decide", headers=c.csrf, json={"decision": decision, "comment": comment})
    assert r.status_code == expect, r.text
    return r.json()


def get(c, inst):
    return c.get(f"/api/approval/instances/{inst}").json()["instance"]


# ---------- TC3: cấu hình quy trình ----------

def new_process(**over):
    body = {"code": "XD-MOI", "name": "Quy trinh moi", "doc_type": "TT", "package": "XD",
            "steps": [{"department": "Cong truong", "level": "CHT", "role": "CHT", "days": 2, "can_return": True, "return_to_seq": 0},
                      {"department": "Phong CCM", "level": "Truong phong", "role": "TP", "days": 3, "can_return": True, "return_to_seq": 1}]}
    body.update(over)
    return body


def test_tc3_seeded_processes(biz):
    c = biz.as_("pm")
    items = c.get("/api/approval/processes").json()["items"]
    assert len(items) == 18 and all(i["steps_count"] == 3 for i in items)
    assert {i["package"] for i in items} == {"XD", "ME", "TK", "PB"}
    detail = c.get(f"/api/approval/processes/{items[0]['id']}").json()["process"]
    assert [s["role"] for s in detail["steps"]] == ["CHT", "TP", "TGD"]
    assert [s["return_to_seq"] for s in detail["steps"]] == [0, 1, 2]
    only = c.get("/api/approval/processes", params={"doc_type": "QT", "package": "PB"}).json()["items"]
    assert [i["code"] for i in only] == ["PB-QT"]


def test_tc3_only_config_permission_writes(biz):
    for who in ("pm", "qs", "dt", "tp.vt"):
        c = biz.as_(who)
        assert c.post("/api/approval/processes", headers=c.csrf, json=new_process()).status_code == 403, who
    c = biz.as_("nv.ccm")                                              # phòng CCM cấu hình được
    r = c.post("/api/approval/processes", headers=c.csrf, json=new_process())
    assert r.status_code == 200, r.text
    assert [s["seq"] for s in r.json()["process"]["steps"]] == [1, 2]


@pytest.mark.parametrize("mutate,code", [
    (lambda b: b.update(steps=[]), "steps_required"),
    (lambda b: b["steps"][0].update(role="QT"), "step_role"),
    (lambda b: b["steps"][0].update(role="XX"), "step_role"),
    (lambda b: b["steps"][0].update(days=0), "step_days"),
    (lambda b: b["steps"][0].update(days=61), "step_days"),
    (lambda b: b["steps"][0].update(department=" "), "step_department"),
    (lambda b: b["steps"][1].update(return_to_seq=2), "step_return"),       # chỉ về bước đứng trước
    (lambda b: b["steps"][0].update(return_to_seq=1), "step_return"),
    (lambda b: b.update(doc_type="ZZ"), "doc_type_bad"),
    (lambda b: b.update(package="ZZ"), "package_bad"),
    (lambda b: b.update(code="XD TT"), "code_bad"),
    (lambda b: b.update(code="XD-TT"), "process_code_taken"),
    (lambda b: b.update(name=" "), "name_required"),
    (lambda b: b.update(steps=[b["steps"][0]] * 11), "steps_many"),
])
def test_tc3_validation(biz, mutate, code):
    c = biz.as_("admin")
    body = new_process()
    mutate(body)
    r = c.post("/api/approval/processes", headers=c.csrf, json=body)
    assert r.status_code in (409, 422) and r.json()["code"] == code, r.text


def test_tc3_cannot_return_ignores_return_target(biz):
    c = biz.as_("admin")
    body = new_process()
    body["steps"][1].update(can_return=False, return_to_seq=1)
    steps = c.post("/api/approval/processes", headers=c.csrf, json=body).json()["process"]["steps"]
    assert steps[1]["can_return"] is False and steps[1]["return_to_seq"] == 0


def test_tc3_update_version_and_deactivate(biz):
    c = biz.as_("admin")
    p = c.post("/api/approval/processes", headers=c.csrf, json=new_process()).json()["process"]
    body = new_process(version=p["version"], active=False, name="Doi ten")
    r = c.put(f"/api/approval/processes/{p['id']}", headers=c.csrf, json=body)
    assert r.status_code == 200 and r.json()["process"]["active"] is False
    assert c.put(f"/api/approval/processes/{p['id']}", headers=c.csrf, json=body).status_code == 409     # version cũ
    inactive = c.get("/api/approval/processes", params={"include_inactive": "false"}).json()["items"]
    assert "XD-MOI" not in {i["code"] for i in inactive}


def test_tc3_shrink_and_regrow_steps_without_hard_delete(biz):
    c = biz.as_("admin")
    p = c.post("/api/approval/processes", headers=c.csrf, json=new_process()).json()["process"]
    one = new_process(version=p["version"])
    one["steps"] = one["steps"][:1]
    p = c.put(f"/api/approval/processes/{p['id']}", headers=c.csrf, json=one).json()["process"]
    assert [s["seq"] for s in p["steps"]] == [1] and p["steps_count"] == 1
    three = new_process(version=p["version"])
    three["steps"] = three["steps"] + [{"department": "BGD", "level": "TGD", "role": "TGD", "days": 1, "can_return": True, "return_to_seq": 2}]
    p = c.put(f"/api/approval/processes/{p['id']}", headers=c.csrf, json=three).json()["process"]
    assert [s["role"] for s in p["steps"]] == ["CHT", "TP", "TGD"]
    listed = {i["code"]: i for i in c.get("/api/approval/processes").json()["items"]}
    assert listed["XD-MOI"]["steps_count"] == 3


def test_tc3_remove_blocked_while_running_and_soft(biz, app):
    c = biz.as_("admin")
    send(biz)
    pid = process_id(app)
    r = c.post(f"/api/approval/processes/{pid}/remove", headers=c.csrf, json={})
    assert r.status_code == 409 and r.json()["code"] == "in_use"
    free = process_id(app, "ME-TT")
    assert c.post(f"/api/approval/processes/{free}/remove", headers=c.csrf, json={"reason": "khong dung"}).status_code == 200
    with session_scope(app.state.session_factory) as db:
        assert db.get(ApprovalProcess, free).deleted_at is not None                    # xoá mềm
    assert c.get(f"/api/approval/processes/{free}").status_code == 404


# ---------- TC4: ảnh chụp ----------

def test_tc4_snapshot_unaffected_by_later_edit(biz, app):
    inst = send(biz)
    admin = biz.as_("admin")
    pid = process_id(app)
    p = admin.get(f"/api/approval/processes/{pid}").json()["process"]
    steps = [dict(s, level="Cap bac moi", days=9) for s in p["steps"]]
    assert admin.put(f"/api/approval/processes/{pid}", headers=admin.csrf,
                     json={"name": p["name"], "steps": steps, "version": p["version"]}).status_code == 200
    t = get(biz.as_("cht"), inst)
    assert [s["level"] for s in t["steps"]] == ["Chỉ huy trưởng", "Trưởng phòng", "Tổng giám đốc"]    # giữ nguyên bản chụp
    assert [s["days"] for s in t["steps"]] == [1, 2, 3]
    # quy trình đã có hồ sơ dùng: không đổi loại hồ sơ hoặc gói thầu
    r = admin.put(f"/api/approval/processes/{pid}", headers=admin.csrf,
                  json={"name": p["name"], "doc_type": "HD", "version": p["version"] + 1})
    assert r.status_code == 409 and r.json()["code"] == "process_in_use"


def test_tc4_start_rules(biz, app):
    c = biz.as_("qs")
    with session_scope(app.state.session_factory) as db:
        actor = db.scalar(select(User).where(User.email == "qs@azb.test"))
        with pytest.raises(AppError) as e:         # quy trình của loại hồ sơ khác
            approval.start(db, actor, doc_type="HD", doc_id=5, doc_label=None, project_id=biz.pid, process_id=process_id(app, "XD-TT"))
        assert e.value.code == "process_mismatch"
        with pytest.raises(AppError) as e:
            approval.start(db, actor, doc_type=DOC, doc_id=5, doc_label=None, project_id=biz.pid, process_id=999)
        assert e.value.code == "process_inactive"
        with pytest.raises(AppError) as e:         # người được chọn sai vai trò (bước 1 cần CHT)
            approval.start(db, actor, doc_type=DOC, doc_id=5, doc_label=None, project_id=biz.pid, process_id=process_id(app),
                           assignees={1: uid(app, "dt")})
        assert e.value.code == "assignee_role"
        with pytest.raises(AppError) as e:
            approval.start(db, actor, doc_type=DOC, doc_id=5, doc_label=None, project_id=biz.pid, process_id=process_id(app),
                           assignees={9: uid(app, "cht")})
        assert e.value.code == "assignee_step"
    assert c.get("/api/approval/pending").json()["items"] == []        # không có hồ sơ nào bị tạo dở


# ---------- TC5: thứ tự và người duyệt ----------

def test_tc5_order_and_wrong_person(biz, app):
    inst = send(biz, assignees={2: uid(app, "tp.ccm")})
    decide(biz.as_("tp.ccm"), inst, expect=403)                        # chưa tới bước của TP
    decide(biz.as_("qs"), inst, expect=403)                            # người gửi không có vai trò duyệt bước này
    decide(biz.as_("dt"), inst, expect=403)
    t = decide(biz.as_("cht"), inst)["instance"]                       # bước 1: CHT
    assert t["current_seq"] == 2 and t["status"] == "DANG_DUYET"
    decide(biz.as_("cht"), inst, expect=403)                           # bước 2 đã chỉ định tp.ccm
    decide(biz.as_("tp.vt"), inst, expect=403)                         # TP khác, không phải người được chọn
    t = decide(biz.as_("tp.ccm"), inst, comment="dong y")["instance"]
    assert t["current_seq"] == 3
    assert t["actions"][-1]["comment"] == "dong y"


def test_tc5_without_assignee_any_role_holder_can_decide(biz):
    inst = send(biz)
    decide(biz.as_("cht"), inst)
    decide(biz.as_("tp.vt"), inst)                                     # bước 2 không chỉ định: ai có vai trò TP ở dự án đều duyệt


def test_tc5_no_self_approval_except_admin(biz):
    inst = send(biz, who="cht")                                        # CHT tự gửi, bước 1 cần CHT
    decide(biz.as_("cht"), inst, expect=403)
    inst2 = send(biz, who="admin", doc_id=2)                           # QT làm mọi việc ở mọi dự án (quy ước dự án)
    decide(biz.as_("admin"), inst2)


def test_tc5_outsider_cannot_see_or_decide(biz, app, make_user, make_project, grant, login_as):
    other = make_project("O-01", "Du an khac")
    u = make_user("outsider@azb.test", full_name="Outsider")
    grant(u, "CHT", other)                                             # CHT ở dự án khác không duyệt được hồ sơ dự án này
    inst = send(biz)
    c = login_as("outsider@azb.test")
    assert c.get(f"/api/approval/instances/{inst}").status_code == 404
    assert c.post(f"/api/approval/instances/{inst}/decide", headers=c.csrf, json={"decision": "DUYET"}).status_code == 404


# ---------- TC6: trả về ----------

def test_tc6_return_rules_and_resubmit(biz):
    inst = send(biz)
    decide(biz.as_("cht"), inst)                                       # sang bước 2 (TP), trả về bước 1
    r = decide(biz.as_("tp.ccm"), inst, "TRA_VE", None, expect=422)
    assert r["code"] == "reason_required"
    decide(biz.as_("tp.ccm"), inst, "TRA_VE", "ngan", expect=422)      # dưới 10 ký tự
    t = decide(biz.as_("tp.ccm"), inst, "TRA_VE", "Thieu bang khoi luong")["instance"]
    assert t["status"] == "DANG_DUYET" and t["current_seq"] == 1       # về đúng cấp quy trình quy định (bước 1)
    t = decide(biz.as_("cht"), inst, "TRA_VE", "Tra ve nguoi lap sua lai")["instance"]
    assert t["status"] == "TRA_VE"                                     # bước 1 trả về người lập
    assert [a["decision"] for a in t["actions"]] == ["GUI", "DUYET", "TRA_VE", "TRA_VE"]
    decide(biz.as_("cht"), inst, expect=409)                           # đã đóng
    from backend.services import approval as svc_
    with session_scope(biz.app.state.session_factory) as db:
        assert not svc_.is_locked(db, DOC, 1) and svc_.status_of(db, DOC, 1) == "TRA_VE"   # mở khoá để người lập sửa
    inst2 = send(biz)                                                  # gửi lại
    assert get(biz.as_("cht"), inst2)["cycle"] == 2
    assert get(biz.as_("cht"), inst2)["current_seq"] == 1


def test_tc6_step_without_return_permission(biz, app):
    admin = biz.as_("admin")
    body = new_process(code="XD-KO-TRA")
    body["steps"][0].update(can_return=False, return_to_seq=0)
    admin.post("/api/approval/processes", headers=admin.csrf, json=body)
    inst = send(biz, code="XD-KO-TRA")
    r = decide(biz.as_("cht"), inst, "TRA_VE", "Muon tra ve hoso nay", expect=409)
    assert r["code"] == "approval_no_return"
    assert get(biz.as_("cht"), inst)["steps"][0]["can_return"] is False


# ---------- TC7: duyệt xong, khoá, một lần duyệt mỗi hồ sơ ----------

def test_tc7_approved_locks_and_blocks_duplicates(biz):
    inst = send(biz)
    for who in ("cht", "tp.ccm", "tgd"):
        t = decide(biz.as_(who), inst)["instance"]
    assert t["status"] == "DA_DUYET" and t["can_act"] is False
    with session_scope(biz.app.state.session_factory) as db:
        assert approval.is_locked(db, DOC, 1) is True
        assert approval.is_locked(db, DOC, 999) is False
    decide(biz.as_("tgd"), inst, expect=409)
    with session_scope(biz.app.state.session_factory) as db:
        actor = db.scalar(select(User).where(User.email == "qs@azb.test"))
        with pytest.raises(AppError) as e:
            approval.start(db, actor, doc_type=DOC, doc_id=1, doc_label=None, project_id=biz.pid, process_id=process_id(biz.app))
        assert e.value.code == "approval_exists"
    inst_b = send(biz, doc_id=2)                                       # đang duyệt cũng chặn gửi trùng
    with session_scope(biz.app.state.session_factory) as db:
        actor = db.scalar(select(User).where(User.email == "qs@azb.test"))
        with pytest.raises(AppError):
            approval.start(db, actor, doc_type=DOC, doc_id=2, doc_label=None, project_id=biz.pid, process_id=process_id(biz.app))
    assert inst_b != inst


# ---------- TC8: hồ sơ cần xử lý ----------

def test_tc8_pending_per_person_and_overdue(biz, app):
    inst = send(biz, assignees={2: uid(app, "tp.ccm")})
    pend = lambda who: biz.as_(who).get("/api/approval/pending").json()["items"]
    assert [i["id"] for i in pend("cht")] == [inst]
    item = pend("cht")[0]
    assert item["doc_label"] == "TT-001" and item["project_code"] == "B-01" and item["step_level"] == "Chỉ huy trưởng"
    assert item["overdue"] is False and item["submitted_by"] == "qs"
    assert pend("tp.ccm") == [] and pend("qs") == [] and pend("tgd") == []     # chưa tới lượt, người gửi không thấy
    decide(biz.as_("cht"), inst)
    assert pend("cht") == [] and [i["id"] for i in pend("tp.ccm")] == [inst]
    assert pend("tp.vt") == []                                         # bước đã chỉ định người, TP khác không thấy
    with session_scope(app.state.session_factory) as db:               # lùi giờ bắt đầu bước 3 ngày: quá hạn (bước 2 hạn 2 ngày)
        db.get(ApprovalInstance, inst).step_started_at = clock.now() - timedelta(days=3)
    assert pend("tp.ccm")[0]["overdue"] is True
    assert get(biz.as_("tp.ccm"), inst)["overdue"] is True
    admin = biz.as_("admin").get("/api/approval/pending").json()["items"]   # QT thấy và làm được mọi việc
    assert [i["id"] for i in admin] == [inst]


def test_tc8_project_scope_and_inbox(biz, app, make_user, make_project, grant, login_as):
    other = make_project("O-02", "Du an khac 2")
    u = make_user("cht2@azb.test", full_name="CHT 2")
    grant(u, "CHT", other)
    send(biz)
    c2 = login_as("cht2@azb.test")
    assert c2.get("/api/approval/pending").json()["items"] == []       # vai trò ở dự án khác không thấy việc dự án này
    inbox = biz.as_("cht").get("/api/inbox").json()["items"]
    assert [i for i in inbox if i["kind"] == "qltc_approval"], inbox    # hiện ở "Việc chờ tôi"
    assert not [i for i in c2.get("/api/inbox").json()["items"] if i["kind"] == "qltc_approval"]


def test_tc8_document_without_project_needs_explicit_assignee(biz, app):
    inst = send(biz, project=False, assignees={1: uid(app, "cht"), 2: uid(app, "tp.ccm"), 3: uid(app, "tgd")})
    assert [i["id"] for i in biz.as_("cht").get("/api/approval/pending").json()["items"]] == [inst]
    assert biz.as_("pm").get(f"/api/approval/instances/{inst}").status_code == 404     # hồ sơ phòng/ban: chỉ người liên quan
    decide(biz.as_("cht"), inst)


# ---------- TC12: nhật ký ----------

def test_tc12_audit_of_approval_flow(biz, app):
    inst = send(biz)
    decide(biz.as_("cht"), inst)
    decide(biz.as_("tp.ccm"), inst, "TRA_VE", "Can bo sung chung tu")
    admin = biz.as_("admin")
    p = admin.post("/api/approval/processes", headers=admin.csrf, json=new_process()).json()["process"]
    admin.put(f"/api/approval/processes/{p['id']}", headers=admin.csrf, json=new_process(version=p["version"], name="Doi"))
    admin.post(f"/api/approval/processes/{p['id']}/remove", headers=admin.csrf, json={})
    with session_scope(app.state.session_factory) as db:
        actions = set(db.scalars(select(AuditLog.action)))
    assert {"approval.start", "approval.approve", "approval.return", "approval.process_create",
            "approval.process_update", "trash.delete"} <= actions
