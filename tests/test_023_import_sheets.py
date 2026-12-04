"""023: `excel_import.read_sheet(sheet=...)` chọn trang theo tên; gọi cũ không `sheet` vẫn đọc trang đầu."""
import io

import pytest
from openpyxl import Workbook

from backend.errors import AppError
from backend.services import excel_import

COLS = [("a", "Cột A", True), ("b", "Cột B", False)]


def two_sheets() -> bytes:
    wb = Workbook()
    first = wb.active
    first.title = "Trang Một"
    first.append(["Cột A", "Cột B"])
    first.append(["1", "x"])
    second = wb.create_sheet("Tiến độ tổng")
    second.append(["Cột A", "Cột B"])
    second.append(["2", "y"])
    second.append(["3", "z"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_default_reads_first_sheet():
    p = excel_import.read_sheet("a.xlsx", two_sheets(), COLS)
    assert [r["a"] for _, r in p.rows] == ["1"]


@pytest.mark.parametrize("name", ["Tiến độ tổng", "tien do tong", "TIEN DO TONG", "  Tiến Độ  Tổng "])
def test_select_by_name_ignores_case_and_accents(name):
    p = excel_import.read_sheet("a.xlsx", two_sheets(), COLS, sheet=name)
    assert [r["a"] for _, r in p.rows] == ["2", "3"]


def test_list_of_accepted_names():
    p = excel_import.read_sheet("a.xlsx", two_sheets(), COLS, sheet=["Không có", "tien do tong"])
    assert len(p.rows) == 2


def test_missing_sheet_error():
    with pytest.raises(AppError) as e:
        excel_import.read_sheet("a.xlsx", two_sheets(), COLS, sheet="BOQ")
    assert e.value.code == "import_sheet_missing" and e.value.status == 422 and "BOQ" in e.value.message


def test_missing_header_in_selected_sheet():
    with pytest.raises(AppError) as e:
        excel_import.read_sheet("a.xlsx", two_sheets(), [("z", "Cột Z", True)], sheet="Tiến độ tổng")
    assert e.value.code == "import_header_missing"
