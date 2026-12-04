"""Định mức nội bộ AZB (spec 024): nạp từ Excel master và tra cứu. Dữ liệu tự dựng, không chạm file thật."""
import openpyxl
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, Norm, NormRecipe, NormResource
from backend.pagination import PageParams
from backend.services import norms


def _sheet(wb, title, header, rows):
    ws = wb.create_sheet(title)
    ws.append([title])
    ws.append(["Mô tả"])
    ws.append([])
    ws.append(header)           # file thật có 3 dòng giới thiệu rồi mới tới tiêu đề
    for r in rows:
        ws.append(r)


@pytest.fixture()
def xlsx(tmp_path):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    _sheet(wb, "10_UNIT_MASTER", ["UNIT_ID", "UNIT_CODE", "Tên tiếng Việt", "Tên tiếng Anh", "Loại", "Base Unit", "Hệ số quy đổi", "Ghi chú"],
           [["U01", "m3", "mét khối", "cubic meter", "Thể tích", "m3", 1, None], ["U02", "kg", "kilôgam", "kg", "Khối lượng", "kg", 1, None],
            ["U03", "lot", "gói", "lot", "Gói thầu", "lot", 1, None]])
    _sheet(wb, "02_DISCIPLINE_MASTER", ["DISC_ID", "PT_QS Code", "DISC_CODE", "Tên tiếng Việt", "Tên tiếng Anh", "Nhóm giai đoạn", "Số NORM", "Ghi chú"],
           [["D01", "PW", "PILING", "Công tác cọc", "Piling", "Kết cấu phần ngầm", 2, None],
            ["D02", "CO", "CONCRETE", "Bê tông", "Concrete", "Kết cấu phần thân", 1, None], ["TỔNG", None, None, None, None, None, 3, None]])
    _sheet(wb, "04_WORK_TYPE_MASTER", ["WT_ID", "WT_CODE", "Tên tiếng Việt", "Tên tiếng Anh", "Hình thức", "Số WBS", "Số NORM"],
           [["WT01", "A", "Ép cọc", "Pile", "Tự làm", 1, 1], ["WT02", "TG", "Gói thầu phụ", "Sub", "Thầu phụ", 1, 1], ["TỔNG", None, None, None, None, 2, 3]])
    _sheet(wb, "03_WBS_MASTER", ["WBS_ID", "WBS_CODE (MSVT Group)", "Tên WBS tiếng Việt", "DISC_ID", "WT_ID", "Số NORM", "Ghi chú"],
           [["W001", "A-EP-COC", "Công tác ép cọc", "D01", "WT01", 2, None], ["W002", "TG-BT", "Bê tông thầu phụ", "D02", "WT02", 1, None],
            ["TỔNG", None, None, None, None, 3, None]])
    _sheet(wb, "05_NORM_MASTER", ["NORM_CODE", "STATUS", "DISC_ID", "WT_ID", "WBS_ID", "UNIT_ID", "Mô tả công tác", "Đơn vị", "n VT", "n NC", "n MTC"],
           [["CE.CC.D300", "OK", "D01", "WT01", "W001", "U01", "Cắt đầu cọc D300", "cọc", 1, 1, 0],
            ["CE.EP.D300", "OK", "D01", "WT01", "W001", "U01", "Ép cọc D300", "m", 0, 1, 1],
            ["TG_BT_01", "LUMP_SUM", "D02", "WT02", "W002", "U03", "Bê tông thầu phụ", "lot", 1, 0, 0]])
    _sheet(wb, "06_RESOURCE_MASTER", ["RES_CODE", "Tên tài nguyên", "UNIT_ID", "Đơn vị", "Type (VT/NC/MTC)", "Nhóm vật tư", "Gói cung ứng",
                                      "Đơn giá tạm (VND)", "Price Status", "Lead Time (ngày)", "# Dòng dùng"],
           [["NAZB.CCO30", "Nhân công cắt cọc", "U01", "cọc", "NC", None, None, 65000, "PLACEHOLDER", None, 1],
            ["VAZB.XM", "Xi măng", "U02", "kg", "VT", "Xi măng", "Gói 1", 1500, "PLACEHOLDER", "7", 2],
            ["MAZB.EP", "Máy ép cọc", "U01", "ca", "MTC", None, None, None, "PLACEHOLDER", None, 1],
            ["TG_BT_01", "Bê tông thầu phụ", "U03", "lot", "VT", None, None, None, "PLACEHOLDER", None, 1]])
    _sheet(wb, "09_RECIPE_MASTER", ["RECIPE_ID", "NORM_CODE", "RES_CODE", "TYPE", "Định mức (NORM_QTY)", "Hao hụt (WASTE)",
                                    "QTY_FACTOR / 1 đv Norm", "Đơn vị", "UNIT_ID", "Line Cost (VND) =QTY×Price"],
           [[1, "CE.CC.D300", "NAZB.CCO30", "NC", 1, 0, 1, "cọc", "U01", 0],
            [2, "CE.CC.D300", "VAZB.XM", "VT", 5.17, 0.05, 5.4285, "kg", "U02", 0],
            [3, "CE.EP.D300", "NAZB.CCO30", "NC", 1, 0, 1, "m", "U01", 0],
            [4, "CE.EP.D300", "NAZB.CCO30", "NC", 15, 0, 15, "m", "U01", 0],            # cặp trùng: giữ cả hai (file thật có 6 cặp)
            [5, "CE.EP.D300", "MAZB.EP", "MTC", 0.1, 0, 0.1, "ca", "U01", 0],
            [6, "TG_BT_01", "TG_BT_01", "VT", 1, 0, 1, "lot", "U03", 0],
            [7, "KHONG.CO", "VAZB.XM", "VT", 1, 0, 1, "kg", "U02", 0],                   # mã định mức lạ: bỏ
            [8, "CE.CC.D300", "KHONG.CO", "VT", 1, 0, 1, "kg", "U02", 0],                # mã tài nguyên lạ: bỏ
            [9, "CE.CC.D300", "VAZB.XM", "VT", -1, 0, -1, "kg", "U02", 0]])              # số lượng âm: bỏ
    path = tmp_path / "dinh-muc.xlsx"
    wb.save(path)
    wb.close()
    return str(path)


def test_tc1_import_loads_core_and_is_idempotent(app, xlsx):
    """TC1: nạp đủ bảng lõi, bỏ dòng TỔNG, nạp lại không sinh bản sao."""
    with session_scope(app.state.session_factory) as db:
        first = norms.import_workbook(db, xlsx)
        second = norms.import_workbook(db, xlsx)
    assert (first["units_new"], first["disciplines_new"], first["work_types_new"], first["wbs_new"]) == (3, 2, 2, 2)
    assert (first["norms_new"], first["resources_new"], first["recipes_new"], first["recipes_skipped"]) == (3, 4, 6, 3)
    assert second["norms_new"] == 0 and second["recipes_new"] == 0 and second["recipes_updated"] == 6
    with session_scope(app.state.session_factory) as db:
        assert db.query(Norm).count() == 3 and db.query(NormRecipe).count() == 6 and db.query(NormResource).count() == 4
        res = db.scalar(select(NormResource).where(NormResource.code == "VAZB.XM"))
        assert res.lead_time_days == 7 and res.res_type == "VT"                     # chuỗi "7" đọc thành số
        assert db.query(AuditLog).filter(AuditLog.action == "norms.import_excel").count() == 2


def test_tc2_prices_are_not_loaded(app, xlsx):
    """TC2: file ghi giá là placeholder nên không đưa giá vào hệ thống."""
    from backend.models.norms import NormResource as R
    assert not any("price" in c.name for c in R.__table__.columns)


def test_tc3_detail_factor_and_duplicate_pairs(app, xlsx):
    """TC3: hệ số = định mức × (1 + hao hụt); cặp trùng giữ hai dòng theo thứ tự file."""
    with session_scope(app.state.session_factory) as db:
        norms.import_workbook(db, xlsx)
        d = norms.norm_detail(db, "CE.CC.D300")
        assert d["discipline"] == "Công tác cọc" and d["wbs"] == "Công tác ép cọc" and d["unit"] == "m3"
        assert [(x["res_code"], x["qty"], x["waste"], x["factor"]) for x in d["lines"]] == [
            ("NAZB.CCO30", 1.0, 0.0, 1.0), ("VAZB.XM", 5.17, 0.05, 5.4285)]
        ep = norms.norm_detail(db, "CE.EP.D300")
        assert [x["qty"] for x in ep["lines"] if x["res_code"] == "NAZB.CCO30"] == [1.0, 15.0]
        assert {x["type_name"] for x in ep["lines"]} == {"Nhân công", "Máy thi công"}
        with pytest.raises(AppError):
            norms.norm_detail(db, "KHONG.CO")


def test_tc4_list_filters_and_counts(app, xlsx):
    """TC4: lọc theo bộ môn, loại công tác, trạng thái, từ khoá; đếm số dòng VT/NC/MTC."""
    with session_scope(app.state.session_factory) as db:
        norms.import_workbook(db, xlsx)
        rows, total = norms.list_norms(db, PageParams(1, 50))
        assert total == 3
        rows, total = norms.list_norms(db, PageParams(1, 50), discipline="D01")
        assert total == 2 and rows[0]["lines"] == {"VT": 1, "NC": 1, "MTC": 0}
        assert norms.list_norms(db, PageParams(1, 50), status="LUMP_SUM")[1] == 1
        assert norms.list_norms(db, PageParams(1, 50), work_type="WT01")[1] == 2
        assert norms.list_norms(db, PageParams(1, 50), q="ép cọc")[1] == 1
        assert norms.list_norms(db, PageParams(1, 50), q="ce.cc")[1] == 1
        tree = norms.tree(db)
        assert {d["code"]: d["count"] for d in tree["disciplines"]} == {"D01": 2, "D02": 1}
        assert tree["totals"] == {"norms": 3, "resources": 4, "recipes": 6}


def test_tc5_wrong_file_gives_vietnamese_error(app, tmp_path):
    """TC5: file thiếu trang thì báo tiếng Việt, không nạp gì."""
    wb = openpyxl.Workbook()
    wb.active.title = "SaiFile"
    p = tmp_path / "sai.xlsx"
    wb.save(p)
    wb.close()
    with session_scope(app.state.session_factory) as db:
        with pytest.raises(AppError) as err:
            norms.import_workbook(db, str(p))
        assert "thiếu trang" in err.value.message
        assert db.query(Norm).count() == 0


def test_tc6_api_view_only_and_permissions(biz, app, xlsx):
    """TC6: người có quyền xem QLTC tra được; chưa đăng nhập thì bị chặn; không có API ghi."""
    with session_scope(app.state.session_factory) as db:
        norms.import_workbook(db, xlsx)
    c = biz.as_("pm")
    assert c.get("/api/norms/tree").status_code == 200
    r = c.get("/api/norms", params={"discipline": "D01", "page_size": 10})
    assert r.status_code == 200 and r.json()["total"] == 2
    assert c.get("/api/norms/CE.CC.D300").json()["lines"][1]["factor"] == 5.4285
    assert c.get("/api/norms/KHONG.CO").status_code == 404
    assert c.post("/api/norms", headers=c.csrf, json={"code": "X"}).status_code in (404, 405)
    from fastapi.testclient import TestClient
    assert TestClient(app).get("/api/norms").status_code in (401, 403)       # chưa đăng nhập


def test_tc7_cli_import_norms(settings, xlsx, tmp_path):
    """TC7: lệnh `import-norms` báo kết quả; sai đường dẫn thì báo cách sửa."""
    from backend import cli
    lines = []
    code = cli.main(["import-norms", "--file", xlsx], settings=settings, out=lines.append)
    assert code == 0 and "mã định mức 3/0" in lines[0] and "Bỏ 3 dòng công thức" in lines[0]
    code = cli.main(["import-norms", "--file", str(tmp_path / "khong-co.xlsx")], settings=settings, out=lines.append)
    assert code == 1 and "Không thấy file" in lines[-1]
