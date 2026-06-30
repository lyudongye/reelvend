"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-24

执行 engineering/0001_initial_schema.sql（schema 真相源）。
"""
from pathlib import Path
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[2] / "0001_initial_schema.sql"


def upgrade() -> None:
    op.execute(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS
          variant_metrics, videos, shot_assets, compliance_results,
          scripts, variants, jobs, product_images, products,
          credit_ledger, users CASCADE;
        DROP FUNCTION IF EXISTS set_updated_at();
        """
    )
