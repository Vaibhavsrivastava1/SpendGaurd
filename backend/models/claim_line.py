
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Numeric,
    String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class ClaimLine(Base):
    __tablename__ = "claim_lines"

    __table_args__ = (
        CheckConstraint("amount > 0", name="check_positive_amount"),
    )

    line_id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.claim_id"),
        nullable=False,
        index=True
    )

    merchant: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False
    )

    receipt_hash: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        index=True
    )

    claim = relationship("Claim", back_populates="lines")
