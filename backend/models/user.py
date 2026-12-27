
from sqlalchemy import String, CheckConstraint ,ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('USER', 'APPROVER')",
            name="check_valid_user_role"
        ),
    )

    user_id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="USER"
    )
    employee_id: Mapped[int | None] = mapped_column(
    ForeignKey("employees.employee_id"),
    nullable=True,
    index=True
    )
