
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Employee(Base):
    __tablename__ = "employees"

    employee_id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    grade: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    department: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    city_tier: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
    default=True,
    server_default="true",
    nullable=False
)

