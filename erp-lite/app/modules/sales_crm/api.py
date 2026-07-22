from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.crud import generic_crud_router, to_dict
from app.core.database import get_db
from app.core.permissions import require_permission
from app.core.workflow import submit_doc

from .models import (
    Customer,
    Lead,
    PurchaseOrder,
    PurchaseOrderItem,
    Quotation,
    QuotationItem,
    SalesOrder,
    SalesOrderItem,
    Supplier,
)

router = APIRouter(prefix="/api/sales-crm", tags=["Sales/Purchase/CRM"])
router.include_router(generic_crud_router(Customer, "Customer", "/customers", ["CRM"]))
router.include_router(generic_crud_router(Supplier, "Supplier", "/suppliers", ["CRM"]))
router.include_router(generic_crud_router(Lead, "Lead", "/leads", ["CRM"]))


def _create_doc_with_items(db, model, item_model, payload, owner, prefix, party_field):
    doc = model(posting_date=payload.get("posting_date"), owner=owner)
    setattr(doc, party_field, payload.get(party_field))
    db.add(doc)
    db.flush()
    doc.name = f"{prefix}-{doc.id:05d}"
    grand_total = 0.0
    for line in payload.get("items", []):
        grand_total += line["qty"] * line["rate"]
        db.add(item_model(parent_id=doc.id, item_code=line["item_code"], qty=line["qty"], rate=line["rate"]))
    doc.grand_total = grand_total
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/quotations")
def create_quotation(
    payload: dict, db: Session = Depends(get_db), user=Depends(require_permission("Quotation", "create"))
):
    doc = _create_doc_with_items(db, Quotation, QuotationItem, payload, user.username, "QTN", "customer_id")
    return to_dict(doc)


@router.post("/quotations/{doc_id}/submit")
def submit_quotation(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Quotation", "submit"))
):
    doc = db.get(Quotation, doc_id)
    if not doc:
        raise HTTPException(404, "Quotation not found")
    submit_doc(db, doc)
    return to_dict(doc)


@router.post("/quotations/{doc_id}/convert-to-sales-order")
def convert_quotation(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Sales Order", "create"))
):
    qtn = db.get(Quotation, doc_id)
    if not qtn:
        raise HTTPException(404, "Quotation not found")
    if qtn.docstatus != 1:
        raise HTTPException(400, "Quotation must be submitted before conversion")

    so = SalesOrder(
        customer_id=qtn.customer_id, posting_date=qtn.posting_date, grand_total=qtn.grand_total, owner=user.username
    )
    db.add(so)
    db.flush()
    so.name = f"SO-{so.id:05d}"
    for line in qtn.items:
        db.add(SalesOrderItem(parent_id=so.id, item_code=line.item_code, qty=line.qty, rate=line.rate))
    db.commit()
    db.refresh(so)
    return to_dict(so)


@router.post("/sales-orders/{doc_id}/submit")
def submit_sales_order(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Sales Order", "submit"))
):
    doc = db.get(SalesOrder, doc_id)
    if not doc:
        raise HTTPException(404, "Sales Order not found")
    submit_doc(db, doc)
    return to_dict(doc)


@router.post("/purchase-orders")
def create_purchase_order(
    payload: dict, db: Session = Depends(get_db), user=Depends(require_permission("Purchase Order", "create"))
):
    doc = _create_doc_with_items(db, PurchaseOrder, PurchaseOrderItem, payload, user.username, "PO", "supplier_id")
    return to_dict(doc)


@router.post("/purchase-orders/{doc_id}/submit")
def submit_purchase_order(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Purchase Order", "submit"))
):
    doc = db.get(PurchaseOrder, doc_id)
    if not doc:
        raise HTTPException(404, "Purchase Order not found")
    submit_doc(db, doc)
    return to_dict(doc)
