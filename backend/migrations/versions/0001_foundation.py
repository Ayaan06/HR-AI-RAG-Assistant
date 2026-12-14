"""Initial schema, including PostgreSQL vector extension and full-text index."""
from alembic import op

from backend.app import models  # noqa: F401
from backend.app.db import Base

revision = "0001"
down_revision = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(bind)
    if bind.dialect.name == "postgresql":
        op.execute("CREATE INDEX ix_chunks_fts ON policy_chunks USING gin (to_tsvector('english', text))")


def downgrade():
    Base.metadata.drop_all(op.get_bind())
