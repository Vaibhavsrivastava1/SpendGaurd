
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    Text,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Resolution(Base):
    __tablename__ = "resolutions"

    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'INFO_REQUESTED')",
            name="check_resolution_status",
        ),
        CheckConstraint(
            "recommended_action IN ('APPROVE', 'REJECT', 'INFO_REQUESTED')",
            name="check_recommended_action",
        ),
        Index(
            "ix_resolutions_flag_status",
            "flag_id",
            "status",
        ),
    )

    resolution_id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    flag_id: Mapped[int] = mapped_column(
        ForeignKey("flags.flag_id"),
        nullable=False,
        index=True,
    )

    recommended_action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDING",
    )

    draft_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id"),
        nullable=True,
    )

    approved_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id"),
        nullable=True,
    )

    flag = relationship(
        "Flag",
        back_populates="resolutions",
    )

    creator = relationship(
        "User",
        foreign_keys=[created_by],
    )

    approver = relationship(
        "User",
        foreign_keys=[approved_by],
    )

