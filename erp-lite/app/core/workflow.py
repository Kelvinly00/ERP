from fastapi import HTTPException
from sqlalchemy.orm import Session


def submit_doc(db: Session, doc, on_submit=None):
    """Draft(0) -> Submitted(1), mirroring Frappe's submittable documents.
    `on_submit` is where side effects live (post GL entries, update stock, ...)."""
    if doc.docstatus != 0:
        raise HTTPException(400, "Only draft documents can be submitted")
    if on_submit:
        on_submit(db, doc)
    doc.docstatus = 1
    db.commit()
    db.refresh(doc)
    return doc


def cancel_doc(db: Session, doc, on_cancel=None):
    """Submitted(1) -> Cancelled(2)."""
    if doc.docstatus != 1:
        raise HTTPException(400, "Only submitted documents can be cancelled")
    if on_cancel:
        on_cancel(db, doc)
    doc.docstatus = 2
    db.commit()
    db.refresh(doc)
    return doc
