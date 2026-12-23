
from sqlalchemy import ForeignKey, String, Float, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Flag(Base):
    __tablename__ = "flags"

    flag_id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.claim_id"),
        nullable=False,
        index=True
    )

    rule_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    score: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="OPEN",
        index=True
    )

    explanation: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    claim = relationship("Claim")
    resolutions = relationship(
        "Resolution",
        back_populates="flag"
    )
