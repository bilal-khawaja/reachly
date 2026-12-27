"""job hunt: notes replaces follow_up_on

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-24
"""
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE job_applications ADD COLUMN notes TEXT, DROP COLUMN follow_up_on")


def downgrade() -> None:
    op.execute("ALTER TABLE job_applications ADD COLUMN follow_up_on DATE, DROP COLUMN notes")
