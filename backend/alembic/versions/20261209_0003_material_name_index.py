"""Align the normalized material-name index with ORM metadata.

Revision ID: 0003
Revises: 0002
"""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("uq_materials_normalized_name", table_name="materials")
    op.create_index(
        "uq_materials_normalized_name",
        "materials",
        [sa.text("lower(name)")],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_materials_normalized_name", table_name="materials")
    op.create_index(
        "uq_materials_normalized_name",
        "materials",
        [sa.text("lower(trim(name))")],
        unique=True,
    )
