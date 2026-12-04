"""023: cột tuỳ chọn Mã định mức ở sheet BOQ (TC11–TC13). Bảng `norms` do test tự dựng, không chạm dữ liệu thật."""
import io
from datetime import date

from openpyxl import Workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import CashflowBoqLine, Norm, NormDiscipline, NormRecipe
from tests.test_023_cashflow import GOOD_ITEMS, ITEM_HEAD, commit, get, imp
from tests.test_005_b2 import pl  # noqa: F401

HEAD = ("Mã hạng mục", "STT", "Nội dung", "ĐVT", "Khối lượng", "Đơn giá CĐT", "Đơn giá ngân sách", "Thành tiền CĐT", "Thành tiền ngân sách", "Mã định mức")


def book_with_norms(codes, with_column=True):
    """Hai dòng BOQ (MONG, THAN); `codes` là mã định mức của từng dòng."""
    wb = Workbook()
    ws = wb.active
    ws.title = "BOQ"
    ws.append(list(HEAD if with_column else HEAD[:-1]))
    rows = [("MONG", "1", "Cọc", "m", "100", 6_000_000, 4_000_000, None, None), ("THAN", "2", "Bê tông", "m3", "50", 12_000_000, 9_000_000, None, None)]
    for r, code in zip(rows, codes):
        ws.append(list(r) + ([code] if with_column else []))
    p = wb.create_sheet("Tiến độ tổng")
    p.append(list(ITEM_HEAD))
    for r in GOOD_ITEMS:
        p.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def seed_norms(biz):
    with session_scope(biz.app.state.session_factory) as db:
        db.add(NormDiscipline(code="D02", name="Bê tông"))
        db.add(Norm(code="BT.CV.M300-B", status="OK", discipline_code="D02", description="Bê tông cột, vách M300 (bơm)", unit_text="m3"))
        db.add(Norm(code="CE.EP.D300", status="OK", discipline_code=None, description="Ép cọc D300", unit_text="m"))
        for i, (res, kind) in enumerate([("VT1", "VT"), ("VT2", "VT"), ("NC1", "NC"), ("MTC1", "MTC")], start=1):
            db.add(NormRecipe(source_id=i, norm_code="BT.CV.M300-B", res_code=res, res_type=kind, qty=1.0))


def lines_in_db(biz):
    with session_scope(biz.app.state.session_factory) as db:
        return [(l.item_code, l.norm_code) for l in db.scalars(select(CashflowBoqLine).order_by(CashflowBoqLine.id))]


def test_tc11_column_is_optional_and_code_is_stored_canonical(pl):
    seed_norms(pl)
    c = pl.as_("qs")
    commit(c, pl, book_with_norms([None, None], with_column=False))                       # không có cột: vẫn nhập được
    assert lines_in_db(pl) == [("MONG", None), ("THAN", None)]
    commit(c, pl, book_with_norms(["ce.ep.d300", "bt.cv.m300-b"]))                         # khác hoa thường: lưu mã gốc
    assert lines_in_db(pl)[2:] == [("MONG", "CE.EP.D300"), ("THAN", "BT.CV.M300-B")]


def test_tc12_unknown_code_warns_but_imports_and_too_long_is_error(pl):
    seed_norms(pl)
    c = pl.as_("qs")
    pre = imp(c, pl, book_with_norms(["KHONG.CO.MA", "BT.CV.M300-B"]))
    assert pre["can_commit"] is True and pre["errors"] == []
    assert any("KHONG.CO.MA" in w and "Dòng 2" in w for w in pre["warnings"])
    assert not any("BT.CV.M300-B" in w for w in pre["warnings"])
    bad = imp(c, pl, book_with_norms(["X" * 41, None]))
    assert bad["can_commit"] is False
    assert any("BOQ · Mã định mức" == e["column"] and e["row"] == 2 for e in bad["errors"])


def test_tc12_empty_norm_table_gives_one_warning(pl):
    c = pl.as_("qs")                                                                      # chưa nạp định mức
    pre = imp(c, pl, book_with_norms(["BT.CV.M300-B", "CE.EP.D300"]))
    assert pre["can_commit"] is True
    assert [w for w in pre["warnings"] if "chưa có dữ liệu" in w] and not any("Dòng" in w for w in pre["warnings"])


def test_tc13_api_returns_boq_lines_with_norm_info(pl):
    seed_norms(pl)
    c = pl.as_("qs")
    commit(c, pl, book_with_norms(["BT.CV.M300-B", "KHONG.CO.MA"]))
    lines = {l["item_code"]: l for l in get(c, pl)["boq_lines"]}
    assert lines["MONG"]["norm"] == {"name": "Bê tông cột, vách M300 (bơm)", "discipline": "Bê tông", "unit": "m3", "recipe": {"VT": 2, "NC": 1, "MTC": 1}}
    assert lines["MONG"]["norm_code"] == "BT.CV.M300-B"
    assert lines["THAN"]["norm_code"] == "KHONG.CO.MA" and lines["THAN"]["norm"] is None
    viewer = get(pl.as_("tgd"), pl)["boq_lines"]                                          # người chỉ xem cũng thấy thông tin định mức
    assert next(l for l in viewer if l["item_code"] == "MONG")["norm"]["discipline"] == "Bê tông"


def book_rows(rows):
    """`rows`: (mã hạng mục, nội dung, đvt, mã định mức) cho hai dòng; khối lượng và đơn giá cố định."""
    wb = Workbook()
    ws = wb.active
    ws.title = "BOQ"
    ws.append(list(HEAD))
    for (code, name, unit, norm), (q, rp, cp) in zip(rows, [("100", 6_000_000, 4_000_000), ("50", 12_000_000, 9_000_000)]):
        ws.append([code, "1", name, unit, q, rp, cp, None, None, norm])
    p = wb.create_sheet("Tiến độ tổng")
    p.append(list(ITEM_HEAD))
    for r in GOOD_ITEMS:
        p.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_tc15_blank_name_and_unit_are_inherited_from_norm_but_filled_cells_are_kept(pl):
    seed_norms(pl)
    c = pl.as_("qs")
    data = book_rows([("MONG", "", "", "ce.ep.d300"), ("THAN", "Bê tông thầu phụ", "khối", "BT.CV.M300-B")])
    pre = imp(c, pl, data)
    assert pre["can_commit"] is True and pre["errors"] == []
    assert pre["summary"]["from_norm"] == 1                                              # chỉ dòng 1 có ô bị bỏ trống
    imp(c, pl, data, "commit", pre["sha256"])
    lines = {l["item_code"]: l for l in get(c, pl)["boq_lines"]}
    assert (lines["MONG"]["name"], lines["MONG"]["unit"]) == ("Ép cọc D300", "m")        # kế thừa
    assert (lines["THAN"]["name"], lines["THAN"]["unit"]) == ("Bê tông thầu phụ", "khối")  # ô đã điền: giữ nguyên, không ghi đè


def test_tc16_blank_name_still_errors_without_a_valid_norm_code(pl):
    seed_norms(pl)
    c = pl.as_("qs")
    for norm in (None, "KHONG.CO.MA"):
        bad = imp(c, pl, book_rows([("MONG", "", "m", norm), ("THAN", "Bê tông", "m3", None)]))
        assert bad["can_commit"] is False
        assert any(e["column"] == "BOQ · Nội dung" and e["row"] == 2 for e in bad["errors"]), bad["errors"]

