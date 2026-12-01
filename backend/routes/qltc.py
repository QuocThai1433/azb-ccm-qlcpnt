"""Đối tác và danh mục dùng chung của QLTC (spec 013). Xem: `qltc.view`; thêm, sửa, xoá: `qltc.edit`."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..deps import get_db
from ..permissions import PermittedContext, require_permission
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
    return {"partner_kinds": [{"code": k, "name": v} for k, v in svc.PARTNER_KINDS.items()],
            "catalog_kinds": [{"code": k, "name": v} for k, v in svc.CATALOG_KINDS.items()]}


@router.get("/qltc/partners")
def list_partners(kind: str | None = None, q: str | None = Query(None, max_length=100), include_inactive: bool = True,
                  db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"items": svc.list_partners(db, kind, q, include_inactive)}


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
