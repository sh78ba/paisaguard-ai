"""Document review, transaction provenance and owner preferences."""

import sqlalchemy as sa
from alembic import op

revision = "d2_documents"
down_revision = "6037c245ddc0"


def owner():
    return (
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False, index=True
        ),
    )


def upgrade():
    op.create_table(
        "documents",
        *owner(),
        *(
            sa.Column(n, sa.String, nullable=False)
            for n in ("name", "kind", "digest", "state", "attempt")
        ),
        sa.Column("started", sa.DateTime, nullable=False),
        sa.Column("provider_id", sa.String),
        sa.Column("error", sa.String),
        *(sa.Column(n, sa.JSON) for n in ("result", "drafts", "imported")),
        sa.UniqueConstraint("user_id", "digest"),
        sa.UniqueConstraint("user_id", "id"),
    )
    op.create_table(
        "merchant_rules",
        *owner(),
        sa.Column("merchant", sa.String, nullable=False),
        sa.Column("category_id", sa.Integer, nullable=False),
        sa.UniqueConstraint("user_id", "merchant"),
        sa.ForeignKeyConstraint(
            ["user_id", "category_id"],
            ["transaction_categories.user_id", "transaction_categories.id"],
        ),
    )
    op.create_table(
        "leak_decisions",
        *owner(),
        sa.Column("opportunity", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.UniqueConstraint("user_id", "opportunity"),
    )
    with op.batch_alter_table("transactions") as batch:
        for name in (
            "document_id",
            "source_index",
            "reference",
            "currency",
            "direction",
        ):
            batch.add_column(
                sa.Column(
                    name,
                    sa.Integer
                    if name in ("document_id", "source_index")
                    else sa.String,
                )
            )
        batch.create_foreign_key(
            "fk_document_owner",
            "documents",
            ["user_id", "document_id"],
            ["user_id", "id"],
        )
        batch.create_unique_constraint(
            "uq_document_row", ["document_id", "source_index"]
        )


def downgrade():
    with op.batch_alter_table("transactions") as batch:
        batch.drop_constraint("uq_document_row", type_="unique")
        batch.drop_constraint("fk_document_owner", type_="foreignkey")
        for name in (
            "document_id",
            "source_index",
            "reference",
            "currency",
            "direction",
        ):
            batch.drop_column(name)
    for name in ("leak_decisions", "merchant_rules", "documents"):
        op.drop_table(name)
