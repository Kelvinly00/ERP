from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.crud import generic_crud_router, to_dict
from app.core.database import get_db
from app.core.permissions import require_permission
from app.core.workflow import submit_doc

from .models import Bin, Item, StockEntry, StockEntryItem, Warehouse

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])
router.include_router(generic_crud_router(Item, "Item", "/items", ["Inventory"]))
router.include_router(generic_crud_router(Warehouse, "Warehouse", "/warehouses", ["Inventory"]))


@router.post("/stock-entries")
def create_stock_entry(
    payload: dict, db: Session = Depends(get_db), user=Depends(require_permission("Stock Entry", "create"))
):
    se = StockEntry(posting_date=payload.get("posting_date"), purpose=payload.get("purpose"), owner=user.username)
    db.add(se)
    db.flush()
    se.name = f"STE-{se.id:05d}"
    for line in payload.get("items", []):
        db.add(
            StockEntryItem(
                parent_id=se.id,
                item_id=line["item_id"],
                warehouse_id=line["warehouse_id"],
                qty=line["qty"],
                rate=line.get("rate", 0),
            )
        )
    db.commit()
    db.refresh(se)
    return to_dict(se)


def _apply_stock_impact(db: Session, se: StockEntry):
    sign = -1 if se.purpose == "Issue" else 1
    for line in se.items:
        b = db.query(Bin).filter_by(item_id=line.item_id, warehouse_id=line.warehouse_id).first()
        if not b:
            b = Bin(item_id=line.item_id, warehouse_id=line.warehouse_id, actual_qty=0)
            db.add(b)
            db.flush()
        b.actual_qty += sign * line.qty


@router.post("/stock-entries/{doc_id}/submit")
def submit_stock_entry(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Stock Entry", "submit"))
):
    se = db.get(StockEntry, doc_id)
    if not se:
        raise HTTPException(404, "Stock Entry not found")
    submit_doc(db, se, on_submit=_apply_stock_impact)
    return to_dict(se)


@router.get("/stock-entries/{doc_id}")
def get_stock_entry(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Stock Entry", "read"))
):
    se = db.get(StockEntry, doc_id)
    if not se:
        raise HTTPException(404, "Stock Entry not found")
    data = to_dict(se)
    data["items"] = [
        {"item_id": i.item_id, "warehouse_id": i.warehouse_id, "qty": i.qty, "rate": i.rate} for i in se.items
    ]
    return data


@router.get("/stock-balance")
def stock_balance(db: Session = Depends(get_db), user=Depends(require_permission("Item", "read"))):
    return [to_dict(b) for b in db.query(Bin).all()]
