
from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.employee_id"),
        nullable=False,
        index=True
    )

    claim_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    submission_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="SUBMITTED"
    )

    employee = relationship("Employee")
    lines = relationship(
        "ClaimLine",
        back_populates="claim",
        cascade="all, delete-orphan"
    )
