"""Đối tác và danh mục dùng chung của QLTC (spec 013). Xem: `qltc.view`; thêm, sửa, xoá: `qltc.edit`."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..deps import get_db
from ..permissions import PermittedContext, require_permission
from ..pagination import PageParams, page_params
from ..services import object_catalog
from ..services import qltc_catalog as svc

router = APIRouter()
viewer = require_permission("qltc.view")
editor = require_permission("qltc.edit")


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class PartnerIn(BaseModel):
    code: str | None = None
    name: str | None = None
    kind: str | None = None
    address: str | None = None
    tax_code: str | None = None
    note: str | None = None
    active: bool | None = None
    group_code: str | None = None
    object_type: str | None = None
    legal_form: str | None = None
    province: str | None = None
    contact: str | None = None
    phone: str | None = None
    version: int | None = None


class AccountIn(BaseModel):
    account_no: str | None = None
    bank_name: str | None = None
    is_default: bool | None = None
    version: int | None = None


class ItemIn(BaseModel):
    kind: str | None = None
    code: str | None = None
    name: str | None = None
    value: int | None = None
    note: str | None = None
    sort_order: int | None = None
    active: bool | None = None
    version: int | None = None


class RemoveIn(BaseModel):
    reason: str | None = None


def _data(body: BaseModel, *drop: str) -> dict:
    return {k: v for k, v in body.model_dump(exclude_unset=True).items() if k not in ("version", *drop)}


@router.get("/qltc/meta")
def meta(ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"partner_groups": [{"code": c, "name": n, "parent": p} for c, n, p, _k in svc.PARTNER_GROUPS],
            "partner_kinds": [{"code": k, "name": v} for k, v in svc.PARTNER_KINDS.items()],
            "catalog_kinds": [{"code": k, "name": v} for k, v in svc.CATALOG_KINDS.items()]}


@router.get("/qltc/partners")
def list_partners(kind: str | None = None, q: str | None = Query(None, max_length=100), include_inactive: bool = True,
                  group: str | None = None,
                  db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"items": svc.list_partners(db, kind, q, include_inactive, group)}


@router.post("/qltc/partners")
def create_partner(body: PartnerIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(editor)) -> dict:
    p = svc.create_partner(db, ctx.auth.user, _data(body), _ip(request))
    return {"partner": svc.partner_out(p, [])}


@router.patch("/qltc/partners/{partner_id}")
def update_partner(partner_id: int, body: PartnerIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(editor)) -> dict:
    p = svc.update_partner(db, ctx.auth.user, partner_id, _data(body), body.version, _ip(request))
    accounts = svc._accounts_of(db, [p.id])[p.id]
    return {"partner": svc.partner_out(p, accounts)}


@router.post("/qltc/partners/{partner_id}/remove")
def remove_partner(partner_id: int, body: RemoveIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(editor)) -> dict:
    svc.remove_partner(db, ctx.auth.user, partner_id, body.reason, _ip(request))
    return {"ok": True}


@router.post("/qltc/partners/{partner_id}/accounts")
def add_account(partner_id: int, body: AccountIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    a = svc.add_account(db, ctx.auth.user, partner_id, _data(body), _ip(request))
    return {"account": svc.account_out(a)}


@router.patch("/qltc/partner-accounts/{account_id}")
def update_account(account_id: int, body: AccountIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(editor)) -> dict:
    a = svc.update_account(db, ctx.auth.user, account_id, _data(body), body.version, _ip(request))
    return {"account": svc.account_out(a)}


@router.post("/qltc/partner-accounts/{account_id}/remove")
def remove_account(account_id: int, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(editor)) -> dict:
    svc.remove_account(db, ctx.auth.user, account_id, _ip(request))
    return {"ok": True}


@router.get("/qltc/catalogs")
def list_catalog(kind: str | None = None, include_inactive: bool = True, db: Session = Depends(get_db),
                 ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"items": svc.list_catalog(db, kind, include_inactive)}


@router.post("/qltc/catalogs")
def create_item(body: ItemIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    i = svc.create_item(db, ctx.auth.user, body.kind or "", _data(body, "kind"), _ip(request))
    return {"item": svc.item_out(i)}


@router.patch("/qltc/catalogs/{item_id}")
def update_item(item_id: int, body: ItemIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    i = svc.update_item(db, ctx.auth.user, item_id, _data(body, "kind"), body.version, _ip(request))
    return {"item": svc.item_out(i)}


@router.post("/qltc/catalogs/{item_id}/remove")
def remove_item(item_id: int, body: RemoveIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    svc.remove_item(db, ctx.auth.user, item_id, body.reason, _ip(request))
    return {"ok": True}


# ---------- Danh mục công việc (03/12/2026) ----------

class WorkItemIn(BaseModel):
    code: str | None = None
    name: str | None = None
    unit: str | None = None
    group_code: str | None = None
    cost_type: str | None = None
    active: bool | None = None
    version: int | None = None


@router.get("/qltc/work-tree")
def work_tree(db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return {**object_catalog.work_tree(db), "cost_types": [{"code": k, "name": v} for k, v in object_catalog.COST_TYPES.items()]}


@router.get("/qltc/work-items")
def list_work_items(group: str | None = None, q: str | None = Query(None, max_length=100), include_inactive: bool = True,
                    params: PageParams = Depends(page_params), db: Session = Depends(get_db),
                    ctx: PermittedContext = Depends(viewer)) -> dict:
    items, total = object_catalog.list_items(db, params, group, q, include_inactive)
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}


@router.post("/qltc/work-items")
def create_work_item(body: WorkItemIn, request: Request, db: Session = Depends(get_db),
                     ctx: PermittedContext = Depends(editor)) -> dict:
    return {"item": object_catalog.item_out(object_catalog.create_item(db, ctx.auth.user, _data(body), _ip(request)))}


@router.patch("/qltc/work-items/{item_id}")
def update_work_item(item_id: int, body: WorkItemIn, request: Request, db: Session = Depends(get_db),
                     ctx: PermittedContext = Depends(editor)) -> dict:
    return {"item": object_catalog.item_out(object_catalog.update_item(db, ctx.auth.user, item_id, _data(body), body.version, _ip(request)))}
