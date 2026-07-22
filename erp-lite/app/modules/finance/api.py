from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.crud import generic_crud_router, to_dict
from app.core.database import get_db
from app.core.permissions import require_permission
from app.core.workflow import submit_doc

from .models import Account, GLEntry, JournalEntry, JournalEntryAccount

router = APIRouter(prefix="/api/finance", tags=["Finance"])
router.include_router(generic_crud_router(Account, "Account", "/accounts", ["Finance"]))


@router.post("/journal-entries")
def create_journal_entry(
    payload: dict, db: Session = Depends(get_db), user=Depends(require_permission("Journal Entry", "create"))
):
    lines = payload.get("accounts", [])
    total_debit = sum(l.get("debit", 0) for l in lines)
    total_credit = sum(l.get("credit", 0) for l in lines)
    if round(total_debit, 2) != round(total_credit, 2):
        raise HTTPException(400, "Total debit must equal total credit")

    je = JournalEntry(
        posting_date=payload.get("posting_date"),
        total_debit=total_debit,
        total_credit=total_credit,
        owner=user.username,
    )
    db.add(je)
    db.flush()
    je.name = f"JV-{je.id:05d}"
    for l in lines:
        db.add(
            JournalEntryAccount(
                parent_id=je.id, account_id=l["account_id"], debit=l.get("debit", 0), credit=l.get("credit", 0)
            )
        )
    db.commit()
    db.refresh(je)
    return to_dict(je)


def _post_to_gl(db: Session, je: JournalEntry):
    for line in je.accounts:
        db.add(
            GLEntry(
                posting_date=je.posting_date,
                account_id=line.account_id,
                debit=line.debit,
                credit=line.credit,
                voucher_type="Journal Entry",
                voucher_no=je.name,
            )
        )


@router.post("/journal-entries/{doc_id}/submit")
def submit_journal_entry(
    doc_id: int, db: Session = Depends(get_db), user=Depends(require_permission("Journal Entry", "submit"))
):
    je = db.get(JournalEntry, doc_id)
    if not je:
        raise HTTPException(404, "Journal Entry not found")
    submit_doc(db, je, on_submit=_post_to_gl)
    return to_dict(je)


@router.get("/general-ledger")
def general_ledger(
    account_id: int | None = None,
    db: Session = Depends(get_db),
    user=Depends(require_permission("Account", "read")),
):
    q = db.query(GLEntry)
    if account_id:
        q = q.filter(GLEntry.account_id == account_id)
    return [to_dict(e) for e in q.all()]


@router.get("/trial-balance")
def trial_balance(db: Session = Depends(get_db), user=Depends(require_permission("Account", "read"))):
    result = []
    for acc in db.query(Account).all():
        entries = db.query(GLEntry).filter_by(account_id=acc.id).all()
        debit = sum(e.debit for e in entries)
        credit = sum(e.credit for e in entries)
        if debit or credit:
            result.append(
                {"account": acc.account_name, "debit": debit, "credit": credit, "balance": debit - credit}
            )
    return result
