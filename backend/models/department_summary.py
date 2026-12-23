
from sqlalchemy import String, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class DepartmentSpendSummary(Base):
    __tablename__ = "department_spend_summary"

    department: Mapped[str] = mapped_column(
        String(50),
        primary_key=True
    )

    claim_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    total_spend_inr: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    average_spend_inr: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    flagged_claim_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
