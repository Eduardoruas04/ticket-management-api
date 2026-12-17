"""Consultas parametrizadas. Identificadores vêm de constantes do serviço."""
from collections.abc import Callable
from typing import Any


class Repository:
    def __init__(self, execute: Callable[..., Any], postgres: bool = False):
        self.execute = execute
        self.lock = " FOR UPDATE" if postgres else ""

    def all(self, query: str, **params: Any) -> list[dict]:
        result = self.execute(query, params)
        keys = result.keys() if hasattr(result, "keys") else [d[0] for d in result.description]
        return [dict(zip(keys, row)) for row in result]

    def one(self, query: str, **params: Any) -> dict | None:
        return next(iter(self.all(query, **params)), None)

    def insert(self, table: str, row: dict) -> None:
        cols = ",".join(row)
        values = ",".join(":"+k for k in row)
        self.execute(f"INSERT INTO {table} ({cols}) VALUES ({values})", row)

    def update(self, ticket_id: str, changes: dict) -> None:
        assignments = ",".join(f"{key}=:{key}" for key in changes)
        self.execute(f"UPDATE tickets SET {assignments} WHERE id=:id",
                     dict(changes, id=ticket_id))
