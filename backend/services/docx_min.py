"""Trình tạo tệp Word (.docx) tối giản bằng thư viện chuẩn (zipfile), không cần cài thêm gói (spec 019).

Chỉ có đoạn văn (đậm, căn giữa/phải), bảng có viền, khối chữ ký. Đủ cho biểu mẫu in của QLTC.
"""
import io
import zipfile
from xml.sax.saxutils import escape

_CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                  '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                  '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                  '<Default Extension="xml" ContentType="application/xml"/>'
                  '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                  '</Types>')
_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
         '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
         '</Relationships>')
_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_FONT = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'


def _run(text: str, bold: bool = False, size: int = 26) -> str:
    rpr = f'<w:rPr>{_FONT}{"<w:b/>" if bold else ""}<w:sz w:val="{size}"/></w:rPr>'
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(str(text))}</w:t></w:r>'


class Doc:
    def __init__(self) -> None:
        self._body: list[str] = []

    def para(self, text: str = "", *, bold: bool = False, align: str = "left", size: int = 26, after: int = 80) -> "Doc":
        ppr = f'<w:pPr><w:spacing w:after="{after}"/><w:jc w:val="{align}"/></w:pPr>'
        self._body.append(f"<w:p>{ppr}{_run(text, bold, size) if text else ''}</w:p>")
        return self

    def title(self, text: str) -> "Doc":
        return self.para(text, bold=True, align="center", size=32, after=160)

    def kv(self, rows: list[tuple[str, str]]) -> "Doc":
        """Bảng hai cột: nhãn (đậm) và giá trị."""
        return self.table(None, [[k, v] for k, v in rows], widths=[3400, 6000], bold_first_col=True)

    def table(self, head: list[str] | None, rows: list[list], *, widths: list[int] | None = None, right: tuple[int, ...] = (), bold_first_col: bool = False,
              bold_last_row: bool = False) -> "Doc":
        cols = len(head) if head else (len(rows[0]) if rows else 1)
        widths = widths or [int(9400 / cols)] * cols
        border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="000000"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

        def cell(text, i, bold=False, head_row=False):
            jc = "right" if (i in right and not head_row) else ("center" if head_row else "left")
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="E6EEF7"/>' if head_row else ""
            return (f'<w:tc><w:tcPr><w:tcW w:w="{widths[i]}" w:type="dxa"/>{shade}</w:tcPr><w:p><w:pPr><w:spacing w:after="40"/><w:jc w:val="{jc}"/></w:pPr>'
                    f'{_run(text, bold or head_row, 22)}</w:p></w:tc>')

        out = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
        if head:
            out.append("<w:tr>" + "".join(cell(h, i, head_row=True) for i, h in enumerate(head)) + "</w:tr>")
        for r, row in enumerate(rows):
            last = bold_last_row and r == len(rows) - 1
            out.append("<w:tr>" + "".join(cell("" if v is None else v, i, bold=(bold_first_col and i == 0) or last) for i, v in enumerate(row)) + "</w:tr>")
        out.append("</w:tbl>")
        self._body.append("".join(out))
        self.para("", after=60)
        return self

    def signatures(self, names: list[str]) -> "Doc":
        """Hàng chữ ký: mỗi người một cột, có chỗ ký và ghi họ tên."""
        n = max(len(names), 1)
        w = int(9400 / n)
        cells = "".join(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/></w:pPr>{_run(x, True, 24)}</w:p>'
                        f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr>{_run("(Ký, ghi rõ họ tên)", False, 20)}</w:p>'
                        f'<w:p>{_run("", False)}</w:p><w:p>{_run("", False)}</w:p><w:p>{_run("", False)}</w:p></w:tc>' for x in names)
        self._body.append(f'<w:tbl><w:tblPr><w:tblW w:w="9400" w:type="dxa"/></w:tblPr><w:tblGrid>{"".join(f"<w:gridCol w:w=\"{w}\"/>" for _ in names)}</w:tblGrid><w:tr>{cells}</w:tr></w:tbl>')
        return self

    def to_bytes(self) -> bytes:
        sect = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
        doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {_NS}><w:body>{"".join(self._body)}{sect}</w:body></w:document>'
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", _CONTENT_TYPES)
            z.writestr("_rels/.rels", _RELS)
            z.writestr("word/document.xml", doc)
        return buf.getvalue()
