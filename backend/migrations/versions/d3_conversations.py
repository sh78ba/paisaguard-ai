"""Owner-scoped assistant turns."""

import sqlalchemy as sa
from alembic import op

revision = "d3_conversations"
down_revision = "d2_documents"


def upgrade():
    op.create_table(
        "conversations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False, index=True
        ),
        *(
            sa.Column(k, sa.String, nullable=False)
            for k in ("month", "question", "answer")
        ),
        sa.Column("results", sa.JSON, nullable=False),
        sa.Column("created", sa.DateTime, nullable=False),
    )


def downgrade():
    op.drop_table("conversations")
