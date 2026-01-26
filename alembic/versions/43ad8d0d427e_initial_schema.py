"""Initial schema

Revision ID: 43ad8d0d427e
Revises:
Create Date: 2026-01-26

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "43ad8d0d427e"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "nodes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("node_type", sa.String(50), nullable=False, server_default="generic"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "edges",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "source_node_id",
            sa.Integer(),
            sa.ForeignKey("nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_node_id",
            sa.Integer(),
            sa.ForeignKey("nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("weight", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_index("idx_edges_source", "edges", ["source_node_id"])
    op.create_index("idx_edges_target", "edges", ["target_node_id"])
    op.create_unique_constraint("uq_edges_source_target", "edges", ["source_node_id", "target_node_id"])


def downgrade() -> None:
    op.drop_table("edges")
    op.drop_table("nodes")
