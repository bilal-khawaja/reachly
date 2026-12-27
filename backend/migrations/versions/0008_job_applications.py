"""job hunt: job_applications

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-24
"""
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE job_applications (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            location TEXT NOT NULL DEFAULT 'global' CHECK (location IN ('global', 'local')),
            years_asked TEXT,
            pay TEXT,
            source TEXT,
            link TEXT,
            contact TEXT,
            status TEXT NOT NULL DEFAULT 'not_applied' CHECK (status IN
                ('not_applied', 'applied', 'emailed', 'followed_up', 'replied', 'interview', 'rejected')),
            applied BOOLEAN NOT NULL DEFAULT FALSE,
            founder TEXT,
            founder_email TEXT,
            follow_up_on DATE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX job_applications_user_id_idx ON job_applications (user_id, created_at DESC)")


def downgrade() -> None:
    op.execute("DROP TABLE job_applications")
