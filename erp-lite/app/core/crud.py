from typing import Type

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .database import get_db
from .permissions import require_permission

PROTECTED_FIELDS = {"id", "name", "docstatus", "owner", "creation", "modified", "modified_by"}


def to_dict(obj) -> dict:
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


def generic_crud_router(model: Type, doctype: str, prefix: str, tags: list, name_prefix: str = None):
    """Builds a full CRUD router for any SQLAlchemy model from its column list --
    no per-DocType schema needed, the same 'one engine, many DocTypes' idea Frappe
    uses for its generic /api/resource/<DocType> REST API."""

    router = APIRouter(prefix=prefix, tags=tags)
    editable_fields = [c.name for c in model.__table__.columns if c.name not in PROTECTED_FIELDS]
    code = name_prefix or doctype.upper().replace(" ", "")[:4]

    @router.get("/")
    def list_docs(
        request: Request,
        skip: int = 0,
        limit: int = 50,
        db: Session = Depends(get_db),
        user=Depends(require_permission(doctype, "read")),
    ):
        # Any query param matching a column name filters by equality, e.g.
        # ?work_order_id=3 -- lets every module's list endpoint double as a
        # simple report filter with no per-doctype code.
        q = db.query(model)
        for key, value in request.query_params.items():
            if key in ("skip", "limit") or key not in editable_fields:
                continue
            col = getattr(model, key)
            try:
                value = int(value)
            except ValueError:
                pass
            q = q.filter(col == value)
        return [to_dict(d) for d in q.offset(skip).limit(limit).all()]

    @router.get("/{doc_id}")
    def get_doc(doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission(doctype, "read"))):
        doc = db.get(model, doc_id)
        if not doc:
            raise HTTPException(404, f"{doctype} {doc_id} not found")
        return to_dict(doc)

    @router.post("/")
    def create_doc(payload: dict, db: Session = Depends(get_db), user=Depends(require_permission(doctype, "create"))):
        data = {k: v for k, v in payload.items() if k in editable_fields}
        doc = model(**data)
        if hasattr(doc, "owner"):
            doc.owner = user.username
        db.add(doc)
        db.flush()
        if hasattr(doc, "name") and not doc.name:
            doc.name = f"{code}-{doc.id:05d}"
        db.commit()
        db.refresh(doc)
        return to_dict(doc)

    @router.post("/bulk")
    def bulk_create(
        payload: dict, db: Session = Depends(get_db), user=Depends(require_permission(doctype, "create"))
    ):
        """Batch import for the admin upload page: {"rows": [{...}, {...}]}.
        Each row commits on its own so one bad row (e.g. a duplicate unique
        field) only rolls back itself, not the rows already saved before it."""
        rows = payload.get("rows", [])
        created = []
        errors = []
        for idx, row in enumerate(rows):
            try:
                data = {k: v for k, v in row.items() if k in editable_fields}
                doc = model(**data)
                if hasattr(doc, "owner"):
                    doc.owner = user.username
                db.add(doc)
                db.flush()
                if hasattr(doc, "name") and not doc.name:
                    doc.name = f"{code}-{doc.id:05d}"
                db.commit()
                db.refresh(doc)
                created.append(doc)
            except Exception as e:
                db.rollback()
                errors.append({"row": idx, "error": str(e)})
        return {"created": len(created), "errors": errors, "items": [to_dict(d) for d in created]}

    @router.put("/{doc_id}")
    def update_doc(
        doc_id: int,
        payload: dict,
        db: Session = Depends(get_db),
        user=Depends(require_permission(doctype, "write")),
    ):
        doc = db.get(model, doc_id)
        if not doc:
            raise HTTPException(404, f"{doctype} {doc_id} not found")
        if hasattr(doc, "docstatus") and doc.docstatus != 0:
            raise HTTPException(400, "Cannot edit a submitted/cancelled document")
        for k, v in payload.items():
            if k in editable_fields:
                setattr(doc, k, v)
        db.commit()
        db.refresh(doc)
        return to_dict(doc)

    @router.delete("/{doc_id}")
    def delete_doc(
        doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission(doctype, "delete"))
    ):
        doc = db.get(model, doc_id)
        if not doc:
            raise HTTPException(404, f"{doctype} {doc_id} not found")
        db.delete(doc)
        db.commit()
        return {"ok": True}

    return router
