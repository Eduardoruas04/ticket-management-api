"""Criação interativa de contas de demonstração em banco vazio."""
from getpass import getpass
from uuid import uuid4

from sqlalchemy import text

from api.auth import hasher
from api.database import engine
from api.repository import Repository
from api.service import create

if __name__ == "__main__":
    with engine.begin() as connection:
        db = Repository(lambda query, params: connection.execute(text(query), params))
        for name, role in zip(["admin", "tech", "client"], ["Administrador", "Técnico", "Solicitante"]):
            email = name+"@example.org"
            password = getpass("Senha para "+email+" (12–128 caracteres): ")
            if not 12 <= len(password) <= 128:
                raise ValueError("Comprimento inválido")
            user = dict(id=uuid4().hex, role=role, email=email)
            db.insert("users", dict(user, password_hash=hasher.hash(password)))
            if name == "client":
                create(db, user, dict(title="Impressora", description="Não imprime, fila travada",
                                      impact="Alto", urgency="Médio"))
