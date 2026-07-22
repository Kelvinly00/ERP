from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.crud import generic_crud_router, to_dict
from app.core.database import get_db
from app.core.permissions import require_permission
from app.core.workflow import submit_doc

from .models import CuttingOrder, PackingList, QualityInspection, SewingOutput, WorkOrder

router = APIRouter(prefix="/api/manufacturing", tags=["Manufacturing"])
router.include_router(generic_crud_router(WorkOrder, "Work Order", "/work-orders", ["Manufacturing"]))
router.include_router(generic_crud_router(CuttingOrder, "Cutting Order", "/cutting-orders", ["Manufacturing"]))
router.include_router(
    generic_crud_router(QualityInspection, "Quality Inspection", "/quality-inspections", ["Manufacturing"])
)
router.include_router(generic_crud_router(PackingList, "Packing List", "/packing-lists", ["Manufacturing"]))


def _make_submit_handler(model, doctype: str):
    def handler(
        doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission(doctype, "submit"))
    ):
        doc = db.get(model, doc_id)
        if not doc:
            raise HTTPException(404, f"{doctype} not found")
        submit_doc(db, doc)
        return to_dict(doc)

    return handler


router.add_api_route(
    "/work-orders/{doc_id}/submit", _make_submit_handler(WorkOrder, "Work Order"), methods=["POST"]
)
router.add_api_route(
    "/cutting-orders/{doc_id}/submit", _make_submit_handler(CuttingOrder, "Cutting Order"), methods=["POST"]
)
router.add_api_route(
    "/quality-inspections/{doc_id}/submit",
    _make_submit_handler(QualityInspection, "Quality Inspection"),
    methods=["POST"],
)
router.add_api_route(
    "/packing-lists/{doc_id}/submit", _make_submit_handler(PackingList, "Packing List"), methods=["POST"]
)


@router.post("/sewing-output")
def log_sewing_output(
    payload: dict, db: Session = Depends(get_db), user=Depends(require_permission("Work Order", "write"))
):
    entry = SewingOutput(
        work_order_id=payload["work_order_id"],
        sewing_line=payload.get("sewing_line"),
        operator=payload.get("operator"),
        produced_qty=payload.get("produced_qty", 0),
        defect_qty=payload.get("defect_qty", 0),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return to_dict(entry)


@router.get("/sewing-output")
def list_sewing_output(
    work_order_id: int | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_permission("Work Order", "read")),
):
    q = db.query(SewingOutput)
    if work_order_id is not None:
        q = q.filter(SewingOutput.work_order_id == work_order_id)
    return [to_dict(e) for e in q.order_by(SewingOutput.id.desc()).limit(200).all()]


@router.post("/sewing-output/bulk")
def bulk_sewing_output(
    payload: dict, db: Session = Depends(get_db), user=Depends(require_permission("Work Order", "write"))
):
    rows = payload.get("rows", [])
    created = []
    errors = []
    for idx, row in enumerate(rows):
        try:
            entry = SewingOutput(
                work_order_id=row["work_order_id"],
                sewing_line=row.get("sewing_line"),
                operator=row.get("operator"),
                produced_qty=row.get("produced_qty", 0),
                defect_qty=row.get("defect_qty", 0),
            )
            db.add(entry)
            db.commit()
            db.refresh(entry)
            created.append(entry)
        except Exception as e:
            db.rollback()
            errors.append({"row": idx, "error": str(e)})
    return {"created": len(created), "errors": errors, "items": [to_dict(e) for e in created]}


@router.get("/work-orders/{doc_id}/progress")
def work_order_progress(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Work Order", "read"))
):
    """裁剪 -> 缝纫 -> 质检 -> 打包 流程进度看板"""
    wo = db.get(WorkOrder, doc_id)
    if not wo:
        raise HTTPException(404, "Work Order not found")

    cut_qty = sum(c.qty_pieces_actual for c in db.query(CuttingOrder).filter_by(work_order_id=doc_id))
    sewn_qty = sum(s.produced_qty for s in db.query(SewingOutput).filter_by(work_order_id=doc_id))
    defect_qty = sum(s.defect_qty for s in db.query(SewingOutput).filter_by(work_order_id=doc_id))
    qc_accepted = sum(q.qty_accepted for q in db.query(QualityInspection).filter_by(work_order_id=doc_id))
    packed_qty = sum(p.qty_packed for p in db.query(PackingList).filter_by(work_order_id=doc_id))

    return {
        "work_order": wo.name,
        "qty_to_produce": wo.qty_to_produce,
        "cut_qty": cut_qty,
        "sewn_qty": sewn_qty,
        "defect_qty": defect_qty,
        "qc_accepted_qty": qc_accepted,
        "packed_qty": packed_qty,
    }
