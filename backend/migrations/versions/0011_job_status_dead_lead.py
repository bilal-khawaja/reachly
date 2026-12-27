"""job hunt: "dead_lead" status

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-24
"""
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

OLD = "'not_applied', 'applied', 'emailed', 'followed_up', 'replied', 'interview', 'rejected'"


def _check(values: str) -> None:
    op.execute("ALTER TABLE job_applications DROP CONSTRAINT job_applications_status_check")
    op.execute(f"ALTER TABLE job_applications ADD CONSTRAINT job_applications_status_check CHECK (status IN ({values}))")


def upgrade() -> None:
    _check(f"{OLD}, 'dead_lead'")


def downgrade() -> None:
    op.execute("UPDATE job_applications SET status='rejected' WHERE status='dead_lead'")
    _check(OLD)
