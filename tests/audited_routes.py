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
    ("POST", f"{P}/attachments/link"): "attachment.link",
    ("POST", f"{P}/attachments/{{attachment_id}}/remove"): "attachment.remove",
    ("POST", f"{P}/handover/submit"): "handover.submit",
    ("POST", f"{P}/handover/accept"): "handover.accept",
    ("POST", f"{P}/handover/return"): "handover.return",
    ("POST", f"{P}/boq/import"): "import.boq",
    ("POST", f"{P}/bid-estimates/import"): "import.bid",
}

B1 = {
    ("POST", f"{P}/revs"): "rev.create",
    ("PUT", f"{P}/revs/{{rev_id}}/lines"): "rev.line_create",
    ("POST", f"{P}/revs/{{rev_id}}/lines/{{line_id}}/remove"): "rev.line_remove",
    ("POST", f"{P}/revs/{{rev_id}}/submit"): "rev.submit",
    ("POST", f"{P}/revs/{{rev_id}}/confirm"): "rev.dept_confirm",
    ("POST", f"{P}/revs/{{rev_id}}/approve-pm"): "rev.approve_pm",
    ("POST", f"{P}/revs/{{rev_id}}/approve-final"): "rev.approve_final",
    ("POST", f"{P}/revs/{{rev_id}}/reject"): "rev.reject",
    ("POST", f"{P}/revs/{{rev_id}}/import"): "import.rev",
}

B2 = {
    ("POST", f"{P}/plan"): "plan.create",
    ("POST", f"{P}/plan/next"): "plan.create_next",
    ("PUT", f"{P}/plan/{{vid}}/cells"): "plan.cells",
    ("POST", f"{P}/plan/{{vid}}/tools/even"): "plan.cells",
    ("POST", f"{P}/plan/{{vid}}/tools/percent"): "plan.cells",
    ("POST", f"{P}/plan/{{vid}}/tools/copy-row"): "plan.cells",
    ("POST", f"{P}/plan/{{vid}}/tools/rebalance"): "plan.cells",
    ("POST", f"{P}/plan/{{vid}}/add-weeks"): "plan.add_weeks",
    ("POST", f"{P}/plan/{{vid}}/remove-week"): "plan.remove_week",
    ("POST", f"{P}/plan/{{vid}}/supply"): "plan.supply",
    ("PUT", f"{P}/plan/{{vid}}/supply/{{line_id}}"): "plan.supply",
    ("POST", f"{P}/plan/{{vid}}/supply/{{line_id}}/remove"): "plan.supply_remove",
    ("POST", f"{P}/plan/{{vid}}/submit"): "plan.submit",
    ("POST", f"{P}/plan/{{vid}}/approve"): "plan.approve",
    ("POST", f"{P}/plan/{{vid}}/reject"): "plan.reject",
    ("POST", f"{P}/plan/{{vid}}/discard"): "plan.discard",
    ("POST", f"{P}/plan/{{vid}}/import"): "import.plan",
}

B3 = {
    ("POST", f"{P}/costs"): "cost.create",
    ("POST", f"{P}/costs/verify"): "cost.verify",
    ("PATCH", f"{P}/costs/{{line_id}}"): "cost.update",
    ("POST", f"{P}/costs/{{line_id}}/remove"): "trash.delete",
    ("POST", f"{P}/costs/{{line_id}}/adjust"): "cost.adjust",
    ("PUT", f"{P}/cost-source-rules/{{root_id}}"): "b3.source_rule",
    ("POST", f"{P}/stock-moves"): "stock.create",
    ("PATCH", f"{P}/stock-moves/{{move_id}}"): "stock.update",
    ("POST", f"{P}/stock-moves/{{move_id}}/remove"): "stock.remove",
    ("POST", f"{P}/outputs"): "output.create",
    ("POST", f"{P}/outputs/{{output_id}}/remove"): "output.remove",
    ("POST", f"{P}/periods/{{k}}/close"): "period.close",
    ("POST", f"{P}/costs/import"): "import.cost",
}

CROSS = {
    ("POST", "/api/cross/costs"): "cost.create",
    ("POST", "/api/cross/costs/import"): "import.cost",
    ("POST", "/api/cross/bulk/b3/close_period/precheck"): None,    # chỉ đọc: không ghi nhật ký
    ("POST", "/api/cross/bulk/{step}/{action}"): "rev.approve_pm",   # ghi nhật ký qua hàm dịch vụ của từng bước
    ("POST", "/api/cross/{kind}/import"): "import.rev",         # kind = rev | plan (spec 022); plan ghi import.plan
}

B4 = {
    ("PUT", f"{P}/vo-flags/{{node_id}}"): "vo.flag",
    ("POST", f"{P}/ncrs/{{ncr_id}}/explain"): "ncr.explain",
    ("POST", f"{P}/ncrs/{{ncr_id}}/close"): "ncr.close",
    ("POST", f"{P}/ncrs/{{ncr_id}}/return"): "ncr.return",
}

LIB = "/api/library"
LIBRARY = {
    ("POST", f"{LIB}/folders"): "library.folder.create",
    ("PATCH", f"{LIB}/folders/{{folder_id}}"): "library.folder.rename",
    ("POST", f"{LIB}/folders/{{folder_id}}/delete"): "library.folder.delete",
    ("POST", f"{LIB}/folders/{{folder_id}}/files"): "library.file.upload",
    ("PATCH", f"{LIB}/files/{{file_id}}"): "library.file.note",
    ("POST", f"{LIB}/files/{{file_id}}/delete"): "library.file.delete",
}

B5 = {
    ("POST", f"{P}/change-requests"): "change.create",
    ("PATCH", f"{P}/change-requests/{{change_id}}"): "change.update",
    ("PUT", f"{P}/change-requests/{{change_id}}/lines"): "change.line_create",
    ("POST", f"{P}/change-requests/{{change_id}}/lines/{{line_id}}/remove"): "change.line_remove",
    ("POST", f"{P}/change-requests/{{change_id}}/discard"): "change.discard",
    ("POST", f"{P}/change-requests/{{change_id}}/submit"): "change.submit",
    ("POST", f"{P}/change-requests/{{change_id}}/approve-pm"): "change.approve_pm",
    ("POST", f"{P}/change-requests/{{change_id}}/approve-final"): "change.approve_final",
    ("POST", f"{P}/change-requests/{{change_id}}/reject"): "change.reject",
}

B7 = {
    ("POST", f"{P}/settlement"): "settlement.create",
    ("PATCH", f"{P}/settlement"): "settlement.update",
    ("POST", f"{P}/settlement/submit"): "settlement.submit",
    ("POST", f"{P}/settlement/approve-pm"): "settlement.approve_pm",
    ("POST", f"{P}/settlement/approve-final"): "settlement.approve_final",
    ("POST", f"{P}/settlement/reject"): "settlement.reject",
}

QLTC = {
    ("POST", "/api/qltc/partners"): "partner.create",
    ("PATCH", "/api/qltc/partners/{partner_id}"): "partner.update",
    ("POST", "/api/qltc/partners/{partner_id}/remove"): "trash.delete",
    ("POST", "/api/qltc/partners/{partner_id}/accounts"): "partner.account_add",
    ("PATCH", "/api/qltc/partner-accounts/{account_id}"): "partner.account_update",
    ("POST", "/api/qltc/partner-accounts/{account_id}/remove"): "partner.account_remove",
    ("POST", "/api/qltc/work-items"): "work_item.create",
    ("PATCH", "/api/qltc/work-items/{item_id}"): "work_item.update",
    ("POST", "/api/qltc/catalogs"): "catalog.create",
    ("PATCH", "/api/qltc/catalogs/{item_id}"): "catalog.update",
    ("POST", "/api/qltc/catalogs/{item_id}/remove"): "trash.delete",
    ("POST", "/api/approval/processes"): "approval.process_create",
    ("PUT", "/api/approval/processes/{process_id}"): "approval.process_update",
    ("POST", "/api/approval/processes/{process_id}/remove"): "trash.delete",
    ("POST", "/api/approval/instances/{instance_id}/decide"): "approval.approve",   # hoặc approval.return
}

KHKK = {
    ("POST", f"{P}/khkk"): "khkk.create",
    ("PATCH", f"{P}/khkk/{{plan_id}}"): "khkk.update",
    ("POST", f"{P}/khkk/{{plan_id}}/remove"): "trash.delete",
    ("POST", f"{P}/khkk/{{plan_id}}/lines"): "khkk.line_create",
    ("PATCH", f"{P}/khkk/{{plan_id}}/lines/{{line_id}}"): "khkk.line_update",
    ("POST", f"{P}/khkk/{{plan_id}}/lines/{{line_id}}/remove"): "khkk.line_remove",
    ("POST", f"{P}/khkk/{{plan_id}}/import"): "import.khkk_lines",
    ("POST", f"{P}/khkk/{{plan_id}}/submit"): "approval.start",
    ("POST", f"{P}/khkk/{{plan_id}}/revise"): "khkk.revise",
    ("POST", f"{P}/khkk/{{plan_id}}/signed"): "khkk.signed_add",
    ("POST", f"{P}/khkk/{{plan_id}}/signed/{{attachment_id}}/remove"): "khkk.signed_remove",
}

SUBCONTRACT = {
    ("POST", f"{P}/subcontracts"): "subcontract.create",
    ("PATCH", f"{P}/subcontracts/{{sc_id}}"): "subcontract.update",
    ("PATCH", f"{P}/subcontracts/{{sc_id}}/ccm"): "subcontract.ccm_update",
    ("POST", f"{P}/subcontracts/{{sc_id}}/remove"): "trash.delete",
    ("POST", f"{P}/subcontracts/{{sc_id}}/lines"): "subcontract.line_create",
    ("PATCH", f"{P}/subcontracts/{{sc_id}}/lines/{{line_id}}"): "subcontract.line_update",
    ("POST", f"{P}/subcontracts/{{sc_id}}/lines/{{line_id}}/remove"): "subcontract.line_remove",
    ("POST", f"{P}/subcontracts/{{sc_id}}/import"): "import.subcontract_lines",
    ("POST", f"{P}/subcontracts/{{sc_id}}/terms"): "subcontract.term_create",
    ("PATCH", f"{P}/subcontracts/{{sc_id}}/terms/{{term_id}}"): "subcontract.term_update",
    ("POST", f"{P}/subcontracts/{{sc_id}}/terms/{{term_id}}/remove"): "subcontract.term_remove",
    ("POST", f"{P}/subcontracts/{{sc_id}}/submit"): "approval.start",
    ("POST", f"{P}/subcontracts/{{sc_id}}/docs"): "subcontract.doc_add",
    ("POST", f"{P}/subcontracts/{{sc_id}}/docs/{{att_id}}/remove"): "subcontract.doc_remove",
}

PAYMENT = {
    ("POST", f"{P}/payments"): "payment.create",
    ("PATCH", f"{P}/payments/{{pay_id}}"): "payment.update",
    ("POST", f"{P}/payments/{{pay_id}}/remove"): "trash.delete",
    ("POST", f"{P}/payments/{{pay_id}}/lines"): "payment.line_create",
    ("PATCH", f"{P}/payments/{{pay_id}}/lines/{{line_id}}"): "payment.line_update",
    ("POST", f"{P}/payments/{{pay_id}}/lines/{{line_id}}/remove"): "payment.line_remove",
    ("POST", f"{P}/payments/{{pay_id}}/load-bill"): "payment.bill_load",
    ("POST", f"{P}/payments/{{pay_id}}/import"): "import.payment_bill",
    ("POST", f"{P}/payments/{{pay_id}}/submit"): "approval.start",
    ("POST", f"{P}/payments/{{pay_id}}/docs"): "payment.doc_add",
    ("POST", f"{P}/payments/{{pay_id}}/docs/{{att_id}}/remove"): "payment.doc_remove",
}

BCTC = {
    ("POST", f"{P}/profit-plans"): "bctc.create",
    ("PATCH", f"{P}/profit-plans/{{plan_id}}"): "bctc.update",
    ("POST", f"{P}/profit-plans/{{plan_id}}/remove"): "trash.delete",
    ("POST", f"{P}/profit-plans/{{plan_id}}/lines"): "bctc.line_create",
    ("PATCH", f"{P}/profit-plans/{{plan_id}}/lines/{{line_id}}"): "bctc.line_update",
    ("POST", f"{P}/profit-plans/{{plan_id}}/lines/{{line_id}}/remove"): "bctc.line_remove",
    ("POST", f"{P}/profit-plans/{{plan_id}}/import"): "import.bctc_lines",
    ("POST", f"{P}/profit-plans/{{plan_id}}/submit"): "approval.start",
    ("POST", f"{P}/profit-plans/{{plan_id}}/revise"): "bctc.revise",
    ("POST", f"{P}/profit-plans/{{plan_id}}/signed"): "bctc.signed_add",
    ("POST", f"{P}/profit-plans/{{plan_id}}/signed/{{attachment_id}}/remove"): "bctc.signed_remove",
}

CSETTLE = {
    ("POST", f"{P}/settlements"): "settlement.create",
    ("PATCH", f"{P}/settlements/{{qt_id}}"): "settlement.update",
    ("POST", f"{P}/settlements/{{qt_id}}/remove"): "trash.delete",
    ("POST", f"{P}/settlements/{{qt_id}}/lines"): "settlement.line_create",
    ("PATCH", f"{P}/settlements/{{qt_id}}/lines/{{line_id}}"): "settlement.line_update",
    ("POST", f"{P}/settlements/{{qt_id}}/lines/{{line_id}}/remove"): "settlement.line_remove",
    ("POST", f"{P}/settlements/{{qt_id}}/load-bill"): "settlement.bill_load",
    ("POST", f"{P}/settlements/{{qt_id}}/submit"): "approval.start",
    ("POST", f"{P}/settlements/{{qt_id}}/docs"): "settlement.doc_add",
    ("POST", f"{P}/settlements/{{qt_id}}/docs/{{att_id}}/remove"): "settlement.doc_remove",
}

COVER = {
    ("POST", f"{P}/cover"): "project.cover_set",
    ("POST", f"{P}/cover/remove"): "project.cover_remove",
}

CASHFLOW = {
    ("POST", f"{P}/cashflow/import"): "import.cashflow",
    ("POST", f"{P}/cashflow/{{number}}/remove"): "trash.delete",
}

EXTERNAL: dict = {**COVER, **B0, **B1, **B2, **B3, **CROSS, **B4, **B5, **B7, **LIBRARY, **QLTC, **KHKK, **SUBCONTRACT, **PAYMENT, **CSETTLE, **BCTC, **CASHFLOW}
