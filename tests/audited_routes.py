"""Các route ghi của spec 003 trở đi và hành động nhật ký tương ứng (TC-G8).

`test_001_audit.py::test_every_write_records_audit` đòi mọi route ghi phải được khai báo ở đây hoặc ở danh sách của nó;
mỗi file test tính năng có một test chạy thật quy trình rồi kiểm các hành động này có trong nhật ký.
"""
P = "/api/projects/{project_id}"

B0 = {
    ("POST", f"{P}/contract"): "contract.create",
    ("PATCH", f"{P}/contract"): "contract.update",
    ("POST", f"{P}/boq-lines"): "boq.create",
    ("PATCH", f"{P}/boq-lines/{{line_id}}"): "boq.update",
    ("POST", f"{P}/boq-lines/{{line_id}}/remove"): "boq.remove",
    ("PUT", f"{P}/bid-estimates"): "bid.create",
    ("POST", f"{P}/bid-estimates/{{bid_id}}/remove"): "bid.remove",
    ("POST", f"{P}/handover-notes"): "note.create",
    ("POST", f"{P}/handover-notes/{{note_id}}/remove"): "note.remove",
    ("PUT", f"{P}/handover/no-notes"): "handover.no_notes",
    ("POST", f"{P}/attachments"): "attachment.create",
    ("POST", f"{P}/attachments/{{attachment_id}}/remove"): "attachment.remove",
    ("POST", f"{P}/handover/submit"): "handover.submit",
    ("POST", f"{P}/handover/accept"): "handover.accept",
    ("POST", f"{P}/handover/return"): "handover.return",
    ("POST", f"{P}/boq/import"): "import.boq",
    ("POST", f"{P}/bid-estimates/import"): "import.bid",
}

EXTERNAL: dict = {**B0}
