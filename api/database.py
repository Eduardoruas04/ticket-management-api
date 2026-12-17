import os
from collections.abc import Iterator

from sqlalchemy import create_engine

from api.repository import Repository

engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)


def database() -> Iterator[Repository]:
    """Uma transação por requisição."""
    from sqlalchemy import text

    with engine.begin() as connection:
        yield Repository(lambda sql, params: connection.execute(text(sql), params),
                         connection.dialect.name == "postgresql")
