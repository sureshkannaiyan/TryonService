"""Add global provider selection, failover and encrypted credentials."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_provider_routing"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if not inspect(bind).has_table("provider_configurations"):
        op.create_table(
            "provider_configurations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("configuration_key", sa.String(length=40), nullable=False, unique=True),
            sa.Column("primary_provider", sa.String(length=40), nullable=False, server_default="pruna"),
            sa.Column("fallback_provider", sa.String(length=40), nullable=True),
            sa.Column("automatic_failover", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("openai_model", sa.String(length=120), nullable=False, server_default="gpt-image-2.6-sunburst"),
            sa.Column("openai_credential_encrypted", sa.Text(), nullable=True),
            sa.Column("pruna_model_profile", sa.String(length=120), nullable=False, server_default="p-image-try-on"),
            sa.Column("pruna_credential_encrypted", sa.Text(), nullable=True),
            sa.Column("openai_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("pruna_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("last_health_check_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_health_status", sa.String(length=24), nullable=True),
            sa.Column("last_health_message", sa.String(length=240), nullable=True),
            sa.Column("updated_by_user_id", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    if inspect(bind).has_table("provider_configurations"):
        op.drop_table("provider_configurations")
