"""Goal earmarks and explicit savings confirmations."""

import sqlalchemy as sa
from alembic import op

revision = "d4_planning"
down_revision = "d3_conversations"


def owner():
    return (
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id", sa.Integer, sa.ForeignKey("users.id"), index=True, nullable=False
        ),
    )


def upgrade():
    op.create_table(
        "goals",
        *owner(),
        sa.Column("kind", sa.String, nullable=False),
        *(
            sa.Column(k, sa.BigInteger, nullable=False)
            for k in ("target", "allocated", "monthly")
        ),
        sa.Column("deadline", sa.Date, nullable=False),
        sa.Column("priority", sa.Integer, nullable=False),
    )
    op.create_table(
        "saving_actions",
        *owner(),
        sa.Column("month", sa.String, nullable=False),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("key", sa.String, nullable=False),
        sa.Column("state", sa.String, nullable=False),
        sa.Column("confirmed", sa.BigInteger, nullable=False),
        sa.UniqueConstraint("user_id", "key"),
    )


def downgrade():
    op.drop_table("saving_actions")
    op.drop_table("goals")
