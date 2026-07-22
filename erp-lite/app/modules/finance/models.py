from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.base_model import BaseDocMixin
from app.core.database import Base
from app.core.meta import register_doctype

FINANCE_PERMS = {
    "Administrator": ["read", "write", "create", "delete", "submit"],
    "Accounts User": ["read", "write", "create", "submit"],
}


@register_doctype("Account", module="Finance", permissions=FINANCE_PERMS)
class Account(Base, BaseDocMixin):
    __tablename__ = "account"
    account_name = Column(String(255), nullable=False)
    parent_id = Column(Integer, ForeignKey("account.id"), nullable=True)
    account_type = Column(String(50))  # Asset / Liability / Equity / Income / Expense
    is_group = Column(Boolean, default=False)


@register_doctype("Journal Entry", module="Finance", permissions=FINANCE_PERMS)
class JournalEntry(Base, BaseDocMixin):
    __tablename__ = "journal_entry"
    posting_date = Column(String(20))
    total_debit = Column(Float, default=0)
    total_credit = Column(Float, default=0)
    accounts = relationship("JournalEntryAccount", cascade="all, delete-orphan")


class JournalEntryAccount(Base):
    __tablename__ = "journal_entry_account"
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("journal_entry.id"))
    account_id = Column(Integer, ForeignKey("account.id"))
    debit = Column(Float, default=0)
    credit = Column(Float, default=0)


class GLEntry(Base):
    """Immutable ledger postings -- the source of truth for all financial
    reports, same role as Frappe's GL Entry doctype."""

    __tablename__ = "gl_entry"
    id = Column(Integer, primary_key=True)
    posting_date = Column(String(20))
    account_id = Column(Integer, ForeignKey("account.id"))
    debit = Column(Float, default=0)
    credit = Column(Float, default=0)
    voucher_type = Column(String(50))
    voucher_no = Column(String(140))
