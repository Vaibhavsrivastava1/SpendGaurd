
from datetime import datetime

from sqlalchemy import String, Integer, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class DataQualityCheck(Base):
    __tablename__ = "data_quality_checks"

    check_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    check_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    total_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    failed_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    passed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    checked_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
