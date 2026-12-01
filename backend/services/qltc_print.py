"""In (Word) và xuất (Excel) hồ sơ QLTC, báo cáo hợp đồng (spec 019).

Biểu mẫu dựng từ dữ liệu hồ sơ: Chấp thuận hợp đồng/phụ lục, Thông báo thanh toán, Thông báo quyết toán, Biên bản quyết toán.
Mẫu Word chính thức của AZB chưa có nên bố cục là bản trình bày chuẩn; đổi mẫu chỉ sửa tệp này.
"""
import io
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..models import ContractSettlement, Partner, Project, Subcontract
from . import contract_settlement as qt_svc
from . import khkk
from . import payment as pay_svc
from . import subcontract as sc_svc
from .docx_min import Doc


def money(n) -> str:
    return f"{int(n or 0):,}".replace(",", ".")


def d(x) -> str:
    return x.strftime("%d/%m/%Y") if isinstance(x, date) else ("" if x is None else str(x))


def _head(doc: Doc, project: Project, title: str, sub: str | None = None) -> None:
    doc.para("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", bold=True, align="center", size=24, after=0)
    doc.para("Độc lập – Tự do – Hạnh phúc", bold=True, align="center", size=24, after=160)
    doc.title(title)
    if sub:
        doc.para(sub, align="center", after=120)
    doc.para(f"Dự án: {project.name} ({project.code})", after=40)
    if project.investor:
        doc.para(f"Chủ đầu tư: {project.investor}", after=40)
    if project.location:
        doc.para(f"Địa điểm: {project.location}", after=120)


def _foot(doc: Doc, user_name: str) -> None:
    doc.para(f"In bởi {user_name}, lúc {clock.now().astimezone().strftime('%d/%m/%Y %H:%M')}.", size=18, after=0)


def _bill_rows(lines: list[dict], qty_key: str) -> list[list]:
    return [[l["seq"], l["item"], l["unit"] or "", "" if (l["is_group"] or l["formula"]) else l["contract_qty"],
             "" if (l["is_group"] or l["formula"]) else money(l["unit_price"]), "" if (l["is_group"] or l["formula"]) else l[qty_key], money(l["amount"])] for l in lines]


BILL_HEAD = ["STT", "Hạng mục", "ĐVT", "KL hợp đồng", "Đơn giá", "KL", "Thành tiền"]
BILL_WIDTHS = [700, 3100, 700, 1100, 1300, 1000, 1500]


# ---------- Word ----------

def contract_doc(db: Session, project: Project, sc: Subcontract, user_name: str) -> bytes:
    o = sc_svc.sc_out(db, sc, detail=True)
    v = o["values"]
    doc = Doc()
    _head(doc, project, f"PHIẾU CHẤP THUẬN {o['kind_name'].upper()}", f"Số: {o['number']} · Ngày {d(o['date'])}")
    rows = [("Nội dung", o["content"]), ("Gói thầu", o["package_name"] or o["package"]), ("Loại hợp đồng", o["contract_type_name"] or ""),
            ("Lĩnh vực", ", ".join(o["fields_names"])), ("Công việc", ", ".join(o["works_names"]))]
    if o["parent"]:
        rows.insert(0, ("Phụ lục của hợp đồng", o["parent"]["number"]))
    if o["partner"]:
        rows += [("Đối tác", f"{o['partner']['code']} – {o['partner']['name']}"), ("Địa chỉ", o["partner"]["address"] or "")]
    if o["account"]:
        rows.append(("Tài khoản", f"{o['account']['account_no']} – {o['account']['bank_name']}"))
    rows += [("Đại diện ký", f"{o['signer_name'] or ''} {('– ' + o['signer_title_name']) if o['signer_title_name'] else ''}".strip()),
             ("Giá trị chưa VAT", money(v["value_ex"])), ("Thuế", f"{v['tax_rate_bp'] / 100:g}%"), ("Giá trị gồm VAT", money(v["value_incl"])),
             ("Bảo hành", f"{o['warranty_pct']:g}% · {o['warranty_months'] or 0} tháng"), ("Trạng thái hồ sơ", o["status_name"])]
    if o["kind"] == "PL":
        rows.insert(-3, ("Giá trị điều chỉnh (chưa VAT)", money(o["adjustment"])))
    doc.kv([(k, v2) for k, v2 in rows if v2 is not None])
    if o["terms"]:
        doc.para("Phương thức thanh toán", bold=True)
        doc.table(["Phương thức", "Tỉ lệ", "Giá trị", "Số ngày", "Bảo lãnh"],
                  [[t["method_name"], f"{t['percent_bp'] / 100:g}%", money(t["value"]), str(t["days"]), "Có" if t["guarantee"] else ""] for t in o["terms"]], right=(1, 2, 3))
    if o["lines"]:
        doc.para("Bảng đơn giá khối lượng", bold=True)
        doc.table(["STT", "Hạng mục", "ĐVT", "Khối lượng", "Đơn giá", "Thành tiền"], _contract_rows(o["lines"]), widths=[700, 3600, 800, 1100, 1600, 1600], right=(3, 4, 5))
    doc.para("Ý kiến chấp thuận", bold=True)
    doc.signatures(["Người lập", "Chỉ huy trưởng", "Trưởng phòng CCM", "Tổng giám đốc"])
    _foot(doc, user_name)
    return doc.to_bytes()


def _contract_rows(lines: list[dict]) -> list[list]:
    return [[l["seq"], l["item"], l["unit"] or "", "" if (l["is_group"] or l["formula"]) else l["qty"],
             "" if (l["is_group"] or l["formula"]) else money(l["unit_price"]), money(l["amount"])] for l in lines]


def payment_notice_doc(db: Session, project: Project, p, user_name: str) -> bytes:
    o = pay_svc.pay_out(db, p, detail=True)
    v = o["values"]
    doc = Doc()
    _head(doc, project, "THÔNG BÁO THANH TOÁN", f"Số: {o['number']} · Đợt {o['request_no']} · Ngày {d(o['date'])}")
    rows = [("Hợp đồng", o["contract"]["number"] if o["contract"] else "Không có hợp đồng"), ("Đối tác", f"{o['partner']['code']} – {o['partner']['name']}" if o["partner"] else ""),
            ("Loại thanh toán", f"{o['pay_type']}: {o['pay_type_name'] or ''}"), ("Công việc", ", ".join(o["works_names"]))]
    if o["contract"]:
        rows += [("Giá trị hợp đồng sau điều chỉnh (gồm VAT)", money(v.get("adjusted_incl")))]
    rows += [("Giá trị thực hiện đến kỳ này (chưa VAT)", money(v["done_ex"])), ("Giá trị thực hiện đến kỳ này (gồm VAT)", money(v["done_incl"])),
             ("Giá trị tạm ứng", money(v["advance"])), ("Giá trị hoàn ứng", money(v["recoup"])), ("Tổng giá trị thanh toán đến kỳ này", money(v["total_to_date"])),
             ("Tổng giá trị thanh toán đến kỳ trước", money(v["prev_total"])), ("GIÁ TRỊ ĐỀ NGHỊ THANH TOÁN", money(v["request"]))]
    doc.kv(rows)
    if o["lines"]:
        doc.para("Bảng khối lượng thanh toán", bold=True)
        doc.table(BILL_HEAD, _bill_rows(o["lines"], "work_qty"), widths=BILL_WIDTHS, right=(3, 4, 5, 6))
    doc.signatures(["Chỉ huy trưởng", "Giám sát", "Người lập (QS)"])
    _foot(doc, user_name)
    return doc.to_bytes()


def _qt_rows(o: dict) -> list[tuple[str, str]]:
    v = o["values"]
    rows = [("Hợp đồng", o["contract"]["number"]), ("Đối tác", f"{o['partner']['code']} – {o['partner']['name']}" if o["partner"] else ""),
            ("Giá trị hợp đồng (chưa VAT)", money(v["contract_ex"])), ("Giá trị các phụ lục đã duyệt (chưa VAT)", money(v["appendix_ex"])),
            ("Phát sinh tăng giảm (chưa VAT)", money(v["change_ex"])), ("Giá trị quyết toán (chưa VAT)", money(v["settled_ex"])), ("Thuế", f"{v['tax_rate_bp'] / 100:g}%"),
            ("Giá trị quyết toán (gồm VAT)", money(v["settled_incl"])), ("Trừ các đợt thanh toán trước", money(v["paid_before"])),
            ("Giữ lại bảo hành", money(v["retention"]))]
    if o["guarantee"]:
        rows.append(("Giá trị bảo lãnh bảo hành", money(v["guarantee_value"])))
    rows += [("Ngày bắt đầu bảo hành", d(o["warranty_start"])), ("Ngày kết thúc bảo hành", d(v["warranty_end"])), ("SỐ TIỀN PHẢI THANH TOÁN ĐỢT NÀY", money(v["pay_now"]))]
    return rows


def settlement_doc(db: Session, project: Project, q: ContractSettlement, which: str, user_name: str) -> bytes:
    o = qt_svc.qt_out(db, q, detail=True)
    doc = Doc()
    if which == "minutes":
        _head(doc, project, "BIÊN BẢN QUYẾT TOÁN HỢP ĐỒNG", f"Số: {o['number']} · Ngày {d(o['date'])}")
        doc.para("Hôm nay, các bên gồm:", after=60)
        doc.para("Bên A: Công ty (chủ đầu tư/nhà thầu chính) – đại diện theo phân công của dự án.", after=40)
        partner = o["partner"]
        doc.para(f"Bên B: {partner['name'] if partner else ''}" + (f" – {partner['address']}" if partner and partner["address"] else ""), after=40)
        doc.para(f"Đại diện bên B: {o['signer_name'] or ''}" + (f" – {o['signer_title_name']}" if o["signer_title_name"] else "")
                 + (f" (ủy quyền số {o['auth_no']} ngày {d(o['auth_date'])})" if o["auth_no"] else ""), after=120)
        doc.para("Cùng thống nhất quyết toán hợp đồng với các nội dung sau:", after=60)
        doc.kv(_qt_rows(o))
        doc.para("Bảng khối lượng quyết toán", bold=True)
        doc.table(BILL_HEAD, _bill_rows(o["lines"], "work_qty"), widths=BILL_WIDTHS, right=(3, 4, 5, 6))
        doc.signatures(["Đại diện bên A", "Đại diện bên B"])
    else:
        _head(doc, project, "THÔNG BÁO QUYẾT TOÁN HỢP ĐỒNG", f"Số: {o['number']} · Ngày {d(o['date'])}")
        doc.kv(_qt_rows(o))
        doc.signatures(["Chỉ huy trưởng", "Giám sát", "Người lập (QS)"])
    _foot(doc, user_name)
    return doc.to_bytes()


# ---------- Excel ----------

def _sheet(title: str, info: list[tuple[str, str]], head: list[str], rows: list[list], total: list | None, user_name: str, widths: list[int], money_cols: tuple[int, ...] = ()) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    for k, v in info:
        ws.append([k, v])
    ws.append([])
    ws.append(head)
    fill, bold = PatternFill("solid", fgColor="FFF2B3"), Font(bold=True)
    for c in ws[ws.max_row]:
        c.font, c.fill = bold, fill
    start = ws.max_row + 1
    for r in rows:
        ws.append(r)
    if total:
        ws.append(total)
        for c in ws[ws.max_row]:
            c.font = bold
    for row in ws.iter_rows(min_row=start, max_row=ws.max_row):
        for i in money_cols:
            if i < len(row) and isinstance(row[i].value, (int, float)):
                row[i].number_format = "#,##0"
    ws.append([])
    ws.append([f"Xuất bởi {user_name}, lúc {clock.now().astimezone().strftime('%d/%m/%Y %H:%M')}"])
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _bill_sheet(title, info, lines, qty_key, user_name):
    rows = [[l["seq"], l["item"], l["unit"] or "", l["contract_qty"], l["unit_price"], l[qty_key], l["formula"] or "", l["amount"]] for l in lines]
    total = ["", "Tổng (chưa VAT)", "", "", "", "", "", sum(l["amount"] for l in lines if "." not in l["seq"])]
    return _sheet(title, info, ["STT", "Hạng mục", "ĐVT", "KL hợp đồng", "Đơn giá", "Khối lượng", "Công thức", "Thành tiền"], rows, total, user_name,
                  [8, 40, 8, 14, 16, 14, 24, 18], money_cols=(4, 7))


def contract_xlsx(db: Session, sc: Subcontract, user_name: str) -> bytes:
    o = sc_svc.sc_out(db, sc, detail=True)
    rows = [[l["seq"], l["item"], l["unit"] or "", l["qty"], l["unit_price"], l["formula"] or "", l["amount"]] for l in o["lines"]]
    top = sum(l["amount"] for l in o["lines"] if "." not in l["seq"])
    info = [("Số", o["number"]), ("Ngày", d(o["date"])), ("Nội dung", o["content"]), ("Đối tác", o["partner"]["name"] if o["partner"] else ""),
            ("Giá trị gồm VAT", money(o["values"]["value_incl"])), ("Trạng thái", o["status_name"])]
    return _sheet(f"Bảng đơn giá {o['number']}", info, ["STT", "Hạng mục", "ĐVT", "Khối lượng", "Đơn giá", "Công thức", "Thành tiền"], rows,
                  ["", "Tổng (chưa VAT)", "", "", "", "", top], user_name, [8, 40, 8, 14, 16, 24, 18], money_cols=(4, 6))


def payment_xlsx(db: Session, p, user_name: str) -> bytes:
    o = pay_svc.pay_out(db, p, detail=True)
    v = o["values"]
    if o["kind"] == "NTP":
        info = [("Số", o["number"]), ("Đợt", str(o["request_no"])), ("Hợp đồng", o["contract"]["number"] if o["contract"] else ""),
                ("Đề nghị thanh toán", money(v["request"])), ("Trạng thái", o["status_name"])]
        return _bill_sheet(f"Bill {o['number']}", info, o["lines"], "work_qty", user_name)
    rows = [[l["seq"], l["item"], l["amount"], l["note"] or ""] for l in o["lines"]]
    info = [("Số", o["number"]), ("Đợt", str(o["request_no"])), ("Loại", o["kind_name"]), ("Tổng đến kỳ này", money(v["total_to_date"])), ("Trạng thái", o["status_name"])]
    return _sheet(f"Chi tiết {o['number']}", info, ["STT", "Nội dung", "Số tiền (gồm VAT)", "Ghi chú"], rows, ["", "Tổng kỳ này", v["this"], ""], user_name, [8, 50, 22, 30], money_cols=(2,))


def settlement_xlsx(db: Session, q: ContractSettlement, user_name: str) -> bytes:
    o = qt_svc.qt_out(db, q, detail=True)
    info = [("Số quyết toán", o["number"]), ("Hợp đồng", o["contract"]["number"]), ("Giá trị quyết toán (gồm VAT)", money(o["values"]["settled_incl"])),
            ("Giữ lại bảo hành", money(o["values"]["retention"])), ("Số tiền phải thanh toán", money(o["values"]["pay_now"])), ("Trạng thái", o["status_name"])]
    return _bill_sheet(f"Bill quyết toán {o['number']}", info, o["lines"], "work_qty", user_name)


# ---------- Báo cáo hợp đồng của dự án ----------

def contract_report(db: Session, project: Project) -> dict:
    """Mỗi hợp đồng đã duyệt: giá trị hiệu lực, đã thanh toán, còn lại, quyết toán, bảo hành. Cộng theo cột."""
    budget: dict[int, int] = {}
    for l in khkk.approved_lines(db, project.id):
        budget[l["partner_id"]] = budget.get(l["partner_id"], 0) + l["payment_value"]
    items = []
    for c in db.scalars(select(Subcontract).where(Subcontract.project_id == project.id, Subcontract.kind == "HD", Subcontract.deleted_at.is_(None)).order_by(Subcontract.id)):
        if sc_svc.status_of(db, c) != "DA_DUYET":
            continue
        eff = sc_svc.effective_value(db, c.id)
        paid = pay_svc.last_approved_total(db, c.id)
        qt = db.scalar(select(ContractSettlement).where(ContractSettlement.contract_id == c.id, ContractSettlement.deleted_at.is_(None)))
        qv = qt_svc.values(db, qt) if qt else None
        approved_qt = bool(qt and qt_svc.status_of(db, qt) == "DA_DUYET")
        partner = c.partner_id and db.get(Partner, c.partner_id)
        items.append({"id": c.id, "number": c.number, "content": c.content, "partner": f"{partner.code} – {partner.name}" if partner else "", "plan_budget": budget.get(c.partner_id, 0),
                      "value_incl": eff["value_incl"], "paid": paid, "remaining": eff["value_incl"] - paid,
                      "settlement": {"number": qt.number, "status": qt_svc.status_of(db, qt), "status_name": qt_svc.STATUS_NAMES[qt_svc.status_of(db, qt)],
                                     "settled_incl": qv["settled_incl"], "retention": qv["retention"], "warranty_end": qv["warranty_end"]} if qt else None,
                      "retention_final": qv["retention"] if approved_qt else 0})
    total = {k: sum(i[k] for i in items) for k in ("value_incl", "paid", "remaining", "retention_final")}
    return {"project": {"id": project.id, "code": project.code, "name": project.name}, "items": items, "total": total}


def report_xlsx(db: Session, project: Project, user_name: str) -> bytes:
    r = contract_report(db, project)
    rows = [[i["number"], i["partner"], i["value_incl"], i["paid"], i["remaining"], i["settlement"]["settled_incl"] if i["settlement"] else "",
             i["settlement"]["status_name"] if i["settlement"] else "Chưa quyết toán", i["retention_final"], d(i["settlement"]["warranty_end"]) if i["settlement"] else ""] for i in r["items"]]
    t = r["total"]
    return _sheet(f"Báo cáo hợp đồng {project.code}", [("Dự án", project.name)],
                  ["Hợp đồng", "Đối tác", "Giá trị hiệu lực (gồm VAT)", "Đã thanh toán", "Còn lại", "Giá trị quyết toán", "Quyết toán", "Giữ lại bảo hành", "Hết bảo hành"], rows,
                  ["Tổng cộng", "", t["value_incl"], t["paid"], t["remaining"], "", "", t["retention_final"], ""], user_name, [18, 34, 22, 18, 18, 20, 18, 18, 14], money_cols=(2, 3, 4, 5, 7))
