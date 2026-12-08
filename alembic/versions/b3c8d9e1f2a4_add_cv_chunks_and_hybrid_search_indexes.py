"""add cv_chunks table and hybrid search indexes

Revision ID: b3c8d9e1f2a4
Revises: 71ba485286d3
Create Date: 2026-12-07 21:50:00.000000

"""
from typing import Sequence, Union

import pgvector
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b3c8d9e1f2a4"
down_revision: Union[str, Sequence[str], None] = "71ba485286d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema for Hybrid RAG Search."""
    op.create_table(
        "cv_chunks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("section_type", sa.String(length=50), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", pgvector.sqlalchemy.vector.VECTOR(dim=768), nullable=True),
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_cv_chunks_id"), "cv_chunks", ["id"], unique=False)
    op.create_index(op.f("ix_cv_chunks_user_id"), "cv_chunks", ["user_id"], unique=False)
    op.create_index(
        op.f("ix_cv_chunks_section_type"), "cv_chunks", ["section_type"], unique=False
    )
    op.create_index(
        "ix_cv_chunks_search_vector",
        "cv_chunks",
        ["search_vector"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        "ix_cv_chunks_embedding_hnsw",
        "cv_chunks",
        ["embedding"],
        unique=False,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )

    op.add_column(
        "job_descriptions",
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=True),
    )
    op.execute(
        "UPDATE job_descriptions SET search_vector = to_tsvector('simple', "
        "coalesce(title, '') || ' ' || coalesce(company, '') || ' ' || coalesce(raw_content, ''))"
    )
    op.create_index(
        "ix_job_descriptions_search_vector",
        "job_descriptions",
        ["search_vector"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        "ix_job_descriptions_embedding_hnsw",
        "job_descriptions",
        ["embedding"],
        unique=False,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_job_descriptions_embedding_hnsw", table_name="job_descriptions")
    op.drop_index("ix_job_descriptions_search_vector", table_name="job_descriptions")
    op.drop_column("job_descriptions", "search_vector")

    op.drop_index("ix_cv_chunks_embedding_hnsw", table_name="cv_chunks")
    op.drop_index("ix_cv_chunks_search_vector", table_name="cv_chunks")
    op.drop_index(op.f("ix_cv_chunks_section_type"), table_name="cv_chunks")
    op.drop_index(op.f("ix_cv_chunks_user_id"), table_name="cv_chunks")
    op.drop_index(op.f("ix_cv_chunks_id"), table_name="cv_chunks")
    op.drop_table("cv_chunks")
