from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    for statement in (Path(__file__).parents[1] / "initial.sql").read_text().split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    for table in ("events", "tickets", "sessions", "users"):
        op.drop_table(table)
