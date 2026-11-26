"""Cây mã chi phí của spec 002: quy tắc cây, phạm vi theo phòng, khoá khi đã dùng, cộng dồn tổng, quy mã nguồn."""
from contextlib import contextmanager

import pytest

from backend.db import session_scope
from backend.errors import AppError
from backend.models import CodeMapping, CostCodeTemplate, ProjectCostCode, User
from backend.permissions import Scope
from backend.services import code_tree as ct
from backend.services import code_usage


@contextmanager
def work(app, make_user):
    """Phiên CSDL kèm một người dùng đóng vai người thao tác."""
    uid = make_user("actor@azb.test", full_name="Nguoi Thao Tac")
    with session_scope(app.state.session_factory) as db:
        yield db, db.get(User, uid)


def node(id, code, parent=None, level=1, active=True, name="", unit=None):
    return ct.Node(id, code, parent, level, active, name or code, unit)


# ---------- fixture mẫu (T006) ----------

def test_fixtures_build_tree_and_template(app, make_project, make_tree, make_template):
    pid = make_project("HN-01")
    ids = make_tree(pid, [{"code": "30", "depts": ["VT"], "children": [{"code": "30.01", "children": [{"code": "30.01.01"}]}]}])
    make_template("90", "Nut moi")
    make_template("90.1", "Con", parent="90")
    with session_scope(app.state.session_factory) as db:
        assert db.get(ProjectCostCode, ids["30.01.01"]).level == 3
        assert db.get(ProjectCostCode, ids["30"]).parent_id is None
        assert db.query(CostCodeTemplate).filter_by(code="90.1").one().level == 2


# ---------- TC4: tối đa 4 cấp, mã duy nhất ----------

def add(db, actor, pid, code, parent=None, **kw):
    return ct.create_node(db, actor, ProjectCostCode, project_id=pid, parent_id=parent, code=code,
                          name=kw.pop("name", f"Ten {code}"), **kw)


def test_tc4_max_four_levels_and_unique_code(app, make_user, make_project):
    pid = make_project("HN-01")
    with work(app, make_user) as (db, actor):
        n1 = add(db, actor, pid, "30")
        n2 = add(db, actor, pid, "30.01", n1.id)
        n3 = add(db, actor, pid, "30.01.01", n2.id, unit="kg")
        n4 = add(db, actor, pid, "30.01.01.01", n3.id, unit="m3")
        assert (n1.level, n2.level, n3.level, n4.level) == (1, 2, 3, 4)
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "30.01.01.01.01", n4.id)                     # cấp 5
        assert e.value.code == "tree_depth"
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "30.01", n1.id)                              # trùng mã
        assert e.value.code == "code_duplicate" and e.value.status == 409
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "30.01".upper() + " ", n1.id)                # khác khoảng trắng: vẫn trùng
        assert e.value.code == "code_duplicate"
        add(db, actor, pid, "A-1", n1.id)
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "a-1", n1.id)                                # khác hoa thường: vẫn trùng
        assert e.value.code == "code_duplicate"


def test_tc4_code_format_and_level1_range_and_placement(app, make_user, make_project):
    pid = make_project("HN-01")
    with work(app, make_user) as (db, actor):
        for bad in ("", "   ", "x" * 31, "ab\x07cd"):
            with pytest.raises(AppError) as e:
                add(db, actor, pid, bad)
            assert e.value.code == "code_format" and "code" in e.value.fields
        assert add(db, actor, pid, "  30.5  ", None, allow_out_of_range=True).code == "30.5"   # bỏ dấu cách đầu cuối
        for bad in ("9", "81", "abc", "1000"):
            with pytest.raises(AppError) as e:
                add(db, actor, pid, bad)
            assert e.value.code == "level1_range", bad
        assert add(db, actor, pid, "X9", None, allow_out_of_range=True).level == 1   # QT cho phép ngoài dải
        n80 = add(db, actor, pid, "80")
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "80.01", n80.id)                                     # cấp 2 chỉ dưới 10–70
        assert e.value.code == "placement_l2"
        n70 = add(db, actor, pid, "70")
        c2 = add(db, actor, pid, "70.01", n70.id)
        c3 = add(db, actor, pid, "70.01.01", c2.id)
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "70.01.01.01", c3.id)                                # cấp 4 chỉ dưới 10–60
        assert e.value.code == "placement_l4"


def test_unit_rules(app, make_user, make_project):
    pid = make_project("HN-01")
    with work(app, make_user) as (db, actor):
        n1 = add(db, actor, pid, "30")
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "30.01", n1.id, unit="kg")                           # cấp 2 không có đơn vị tính
        assert e.value.code == "unit_level"
        n2 = add(db, actor, pid, "30.02", n1.id)
        with pytest.raises(AppError) as e:
            add(db, actor, pid, "30.02.01", n2.id, unit="lít")                       # đơn vị lạ
        assert e.value.code == "unit_invalid"
        assert add(db, actor, pid, "30.02.02", n2.id, unit="M2").unit == "m2"        # chuẩn hoá hoa thường


def test_same_code_allowed_in_other_project(app, make_user, make_project):
    p1, p2 = make_project("DA-1"), make_project("DA-2")
    with work(app, make_user) as (db, actor):
        add(db, actor, p1, "30")
        add(db, actor, p2, "30")


# ---------- TC7 (phần logic): phòng hiệu lực và nút ngữ cảnh ----------

def test_tc7_effective_departments_and_context_nodes():
    # 20 (THIETBI=2) → 20.01 (kế thừa) → 20.01.01 (khai riêng VT=1); 30 (VT=1) → 30.01; 40 không khai phòng.
    nodes = [node(1, "20"), node(2, "20.01", 1, 2), node(3, "20.01.01", 2, 3), node(4, "30"),
             node(5, "30.01", 4, 2), node(6, "40")]
    by_id = ct.index(nodes)
    eff = ct.effective_departments(by_id, {1: {2}, 3: {1}, 4: {1}})
    assert eff[2] == frozenset({2})                  # kế thừa từ nút cha
    assert eff[3] == frozenset({1})                  # khai riêng ghi đè
    assert eff[5] == frozenset({1}) and eff[6] == frozenset()

    vt = Scope(roles=frozenset({"TP"}), department_ids=frozenset({1}), all_codes=False)
    seen = {n.code: ctx for n, ctx in ct.filter_by_scope(by_id, eff, vt)}
    assert seen == {"30": False, "30.01": False, "20.01.01": False, "20": True, "20.01": True}   # 20, 20.01 chỉ làm đường dẫn
    assert "40" not in seen                                                          # code 40 không thấy
    everyone = Scope(roles=frozenset({"QS"}), department_ids=frozenset(), all_codes=True)
    assert len(ct.filter_by_scope(by_id, eff, everyone)) == 6
    nobody = Scope(roles=frozenset({"TP"}), department_ids=frozenset({9}), all_codes=False)
    assert ct.filter_by_scope(by_id, eff, nobody) == []


# ---------- TC5: nút đã dùng thì khoá ----------

@pytest.fixture()
def fake_usage():
    """Bộ đếm sử dụng giả: id nút → số dòng dùng nó (giống một bảng ngân sách thật sẽ đăng ký sau)."""
    used: dict[int, int] = {}
    code_usage.register("dòng ngân sách (giả)", lambda db, n: used.get(n.id, 0))
    yield used
    code_usage.unregister("dòng ngân sách (giả)")


def test_tc5_usage_registry(app, make_project, make_tree, fake_usage):
    pid = make_project("HN-01")
    ids = make_tree(pid, [{"code": "30"}])
    with session_scope(app.state.session_factory) as db:
        row = db.get(ProjectCostCode, ids["30"])
        assert code_usage.usage_of(db, row) == [] and not code_usage.is_used(db, row)
        fake_usage[row.id] = 3
        assert code_usage.usage_of(db, row) == [("dòng ngân sách (giả)", 3)]
        assert code_usage.is_used(db, row)
        # Ánh xạ và nút con chỉ chặn xoá, không phải "số liệu" khoá mã.
        db.add(CodeMapping(project_id=pid, source="BRAVO", source_code="A12", source_code_key="a12", project_code_id=row.id))
        db.flush()
        names = [n for n, _ in code_usage.blockers_of(db, row)]
        assert "ánh xạ mã" in names and "dòng ngân sách (giả)" in names
    code_usage.unregister("dòng ngân sách (giả)")
    with session_scope(app.state.session_factory) as db:
        row = db.get(ProjectCostCode, ids["30"])
        assert not code_usage.is_used(db, row)
    code_usage.register("dòng ngân sách (giả)", lambda db, n: 0)   # để fixture dọn không lỗi


def test_tc5_used_code_is_locked(app, make_user, make_project, make_tree, fake_usage):
    pid = make_project("HN-01")
    ids = make_tree(pid, [{"code": "30", "children": [{"code": "30.01"}, {"code": "30.02"}]}, {"code": "40"}])
    with work(app, make_user) as (db, actor):
        row = db.get(ProjectCostCode, ids["30.01"])
        fake_usage[row.id] = 2
        kw = dict(project_id=pid, version=None)
        with pytest.raises(AppError) as e:
            ct.update_node(db, actor, ProjectCostCode, row.id, code="30.99", **kw)
        assert e.value.code == "code_locked"
        with pytest.raises(AppError) as e:
            ct.update_node(db, actor, ProjectCostCode, row.id, parent_id=ids["40"], **kw)
        assert e.value.code == "code_locked"
        # Đổi tên và ngừng dùng vẫn được.
        ct.update_node(db, actor, ProjectCostCode, row.id, name="Ten moi", **kw)
        ct.set_active(db, actor, ProjectCostCode, row.id, False, project_id=pid)
        db.refresh(row)
        assert row.name == "Ten moi" and row.is_active is False and row.code == "30.01"
        # Nút chưa dùng thì đổi mã và chuyển nhánh được.
        other = db.get(ProjectCostCode, ids["30.02"])
        ct.update_node(db, actor, ProjectCostCode, other.id, code="30.77", parent_id=ids["40"], **kw)
        db.refresh(other)
        assert (other.code, other.parent_id, other.level) == ("30.77", ids["40"], 2)


# ---------- TC15: ngừng dùng cả nhánh ----------

def test_tc15_deactivate_branch(app, make_project, make_tree):
    pid = make_project("HN-01")
    ids = make_tree(pid, [{"code": "30", "children": [{"code": "30.01", "children": [{"code": "30.01.01"}]}, {"code": "30.02"}]}])
    with session_scope(app.state.session_factory) as db:
        by_id = ct.index(ct.to_node(r) for r in ct.load_rows(db, ProjectCostCode, pid))
        assert all(ct.effective_active(by_id, i) for i in ids.values())
    with session_scope(app.state.session_factory) as db:
        db.get(ProjectCostCode, ids["30.01"]).is_active = False
    with session_scope(app.state.session_factory) as db:
        by_id = ct.index(ct.to_node(r) for r in ct.load_rows(db, ProjectCostCode, pid))
        assert ct.effective_active(by_id, ids["30"]) and ct.effective_active(by_id, ids["30.02"])
        assert not ct.effective_active(by_id, ids["30.01"]) and not ct.effective_active(by_id, ids["30.01.01"])   # cháu cũng ngừng
        db.get(ProjectCostCode, ids["30.01.01"]).is_active = False   # cháu tự ngừng từ trước
    with session_scope(app.state.session_factory) as db:
        db.get(ProjectCostCode, ids["30.01"]).is_active = True       # bật lại nhánh
    with session_scope(app.state.session_factory) as db:
        by_id = ct.index(ct.to_node(r) for r in ct.load_rows(db, ProjectCostCode, pid))
        assert ct.effective_active(by_id, ids["30.01"])
        assert not ct.effective_active(by_id, ids["30.01.01"])       # nút con đã tự ngừng thì vẫn ngừng


# ---------- TC16: chuyển nút ----------

def test_tc16_move_rules(app, make_user, make_project, make_tree):
    pid = make_project("HN-01")
    ids = make_tree(pid, [
        {"code": "30", "children": [{"code": "30.01", "children": [{"code": "30.01.01", "children": [{"code": "30.01.01.01"}]}]}]},
        {"code": "40", "children": [{"code": "40.01"}]},
        {"code": "80"},
    ])
    with work(app, make_user) as (db, actor):
        def move(code, parent):
            return ct.update_node(db, actor, ProjectCostCode, ids[code], project_id=pid, version=None, parent_id=ids[parent] if parent else None)
        with pytest.raises(AppError) as e:
            move("30", "30.01.01")                                    # vào chính nhánh của nó
        assert e.value.code == "tree_cycle"
        with pytest.raises(AppError) as e:
            move("30", "30")                                          # vào chính nó
        assert e.value.code == "tree_cycle"
        with pytest.raises(AppError) as e:
            move("30.01", "40.01")                                    # nhánh sâu 3 cấp đặt dưới cấp 2 → vượt cấp 4
        assert e.value.code == "tree_depth"
        with pytest.raises(AppError) as e:
            move("30.01", "80")                                       # cấp 2 dưới code 80
        assert e.value.code == "placement_l2"
        moved = move("30.01", "40")                                   # hợp lệ: cả nhánh đổi cha, cấp giữ nguyên
        assert moved.parent_id == ids["40"] and moved.level == 2
        db.expire_all()
        assert db.get(ProjectCostCode, ids["30.01.01.01"]).level == 4
        with pytest.raises(AppError) as e:
            ct.update_node(db, actor, ProjectCostCode, ids["40.01"], project_id=pid, version=None,
                           parent_id=99999)                           # nút cha không tồn tại
        assert e.value.code == "parent_invalid"
        with pytest.raises(AppError) as e:
            move("40.01", None)                                       # thành gốc: mã "40.01" không thuộc dải 10–80
        assert e.value.code == "level1_range"


# ---------- TC11: cộng dồn tổng ----------

def test_tc11_parent_total_equals_children():
    nodes = [node(1, "30"), node(2, "30.01", 1, 2), node(3, "30.01.01", 2, 3), node(4, "30.01.02", 2, 3),
             node(5, "30.02", 1, 2), node(6, "40")]
    big = 12_345_678_901
    values = {3: big, 4: 999_999_999, 5: 7, 6: 5}
    totals = ct.rollup(nodes, values)
    assert totals[2] == big + 999_999_999 and totals[1] == big + 999_999_999 + 7 and totals[6] == 5
    assert all(isinstance(v, int) for v in totals.values())          # số nguyên VND, không số thực
    # Thêm một nút con thì tổng cha tăng đúng.
    nodes.append(node(7, "30.02.01", 5, 3))
    totals2 = ct.rollup(nodes, {**{k: v for k, v in values.items() if k != 5}, 7: 100})
    assert totals2[5] == 100 and totals2[1] == totals[2] + 100
    # Nút vừa có con vừa có giá trị riêng: cộng đôi, từ chối.
    with pytest.raises(ValueError):
        ct.rollup(nodes, {5: 10, 7: 100})
    # Giá trị 0 ở nút có con thì không sao.
    assert ct.rollup(nodes, {5: 0, 7: 100})[5] == 100


# ---------- TC8 (phần logic): quy mã nguồn ----------

def test_tc8_resolve_source_code_unknown_suggests_mapping(app, make_project, make_tree):
    pid = make_project("HN-01")
    ids = make_tree(pid, [{"code": "30", "children": [{"code": "30.01"}]}])
    with session_scope(app.state.session_factory) as db:
        db.add(CodeMapping(project_id=pid, source="BRAVO", source_code="A12", source_code_key="a12", project_code_id=ids["30.01"]))
        db.flush()
        assert ct.resolve_source_code(db, pid, "BRAVO", " a12 ").id == ids["30.01"]    # ánh xạ, không phân biệt hoa thường
        assert ct.resolve_source_code(db, pid, "BRAVO", "30").id == ids["30"]          # trùng mã trong cây
        with pytest.raises(AppError) as e:
            ct.resolve_source_code(db, pid, "BRAVO", "ZZ9")
        assert e.value.code == "source_unmapped" and e.value.status == 422
        assert e.value.extra["suggest_mapping"] == {"source": "BRAVO", "source_code": "ZZ9"}
        with pytest.raises(AppError):
            ct.resolve_source_code(db, pid, "CONG_TRUONG", "A12")                       # ánh xạ của nguồn khác không dùng được
