"""link users to employees

Revision ID: c9d0db45843b
Revises: 874b0e5ba6ee
Create Date: 2026-12-26 16:08:53.833184

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c9d0db45843b"
down_revision: Union[str, Sequence[str], None] = "874b0e5ba6ee"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("employee_id", sa.Integer(), nullable=True)
    )

    op.create_index(
        "ix_users_employee_id",
        "users",
        ["employee_id"],
        unique=False
    )

    op.create_foreign_key(
        "fk_users_employee_id_employees",
        "users",
        "employees",
        ["employee_id"],
        ["employee_id"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_users_employee_id_employees",
        "users",
        type_="foreignkey"
    )

    op.drop_index(
        "ix_users_employee_id",
        table_name="users"
    )

    op.drop_column("users", "employee_id")
