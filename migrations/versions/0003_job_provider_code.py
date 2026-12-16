"""Persist the private inference provider for each accepted try-on job."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_job_provider_code"
down_revision = "0002_provider_routing"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in inspect(bind).get_columns("tryon_jobs")}
    if "provider_code" not in columns:
        op.add_column("tryon_jobs", sa.Column("provider_code", sa.String(length=40), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in inspect(bind).get_columns("tryon_jobs")}
    if "provider_code" in columns:
        op.drop_column("tryon_jobs", "provider_code")
