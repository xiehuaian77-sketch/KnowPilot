"""create knowledge_bases and link documents

Revision ID: 0028_knowledge_bases
Revises: 0027_user_magic_link_epoch

The generator left 0007/0009 as no-ops when teams were disabled. Knowledge
bases are in scope for KnowPilot, so this revision creates the real table.
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from alembic import op

revision = "0028_knowledge_bases"
down_revision = "0027_user_magic_link_epoch"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "knowledge_bases" not in tables:
        op.create_table(
            "knowledge_bases",
            sa.Column(
                "id",
                PG_UUID(as_uuid=True),
                primary_key=True,
                server_default=sa.text("gen_random_uuid()"),
            ),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("collection_name", sa.String(64), nullable=False),
            sa.Column("owner_id", PG_UUID(as_uuid=True), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="SET NULL"),
            sa.UniqueConstraint("collection_name", name="knowledge_bases_collection_name_key"),
        )
        op.create_index("ix_knowledge_bases_owner_id", "knowledge_bases", ["owner_id"])

    doc_cols = {col["name"] for col in inspector.get_columns("rag_documents")}
    if "knowledge_base_id" not in doc_cols:
        op.add_column(
            "rag_documents",
            sa.Column("knowledge_base_id", PG_UUID(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "rag_documents_knowledge_base_id_fkey",
            "rag_documents",
            "knowledge_bases",
            ["knowledge_base_id"],
            ["id"],
            ondelete="SET NULL",
        )
        op.create_index(
            "ix_rag_documents_knowledge_base_id",
            "rag_documents",
            ["knowledge_base_id"],
        )

    conv_cols = {col["name"] for col in inspector.get_columns("conversations")}
    if "active_knowledge_base_ids" not in conv_cols:
        op.add_column(
            "conversations",
            sa.Column("active_knowledge_base_ids", JSONB, nullable=True),
        )


def downgrade() -> None:
    op.drop_index("ix_rag_documents_knowledge_base_id", table_name="rag_documents")
    op.drop_constraint(
        "rag_documents_knowledge_base_id_fkey", "rag_documents", type_="foreignkey"
    )
    op.drop_column("rag_documents", "knowledge_base_id")
    op.drop_column("conversations", "active_knowledge_base_ids")
    op.drop_index("ix_knowledge_bases_owner_id", table_name="knowledge_bases")
    op.drop_table("knowledge_bases")
