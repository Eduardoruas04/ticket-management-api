"""Exercita o servidor Compose com cadastro e login sem pausa entre requisições."""
import secrets
from math import isclose
from uuid import uuid4

import httpx

from triage.inference import classify


def check() -> None:
    credentials = {"email": f"{uuid4().hex}@example.org", "password": secrets.token_hex(20)}
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1/", timeout=15) as client:
        client.post("auth/register", json=credentials).raise_for_status()
        tokens = client.post("auth/login", json=credentials).raise_for_status().json()
        client.headers["Authorization"] = "Bearer " + tokens["access_token"]
        for title, description in [
            ("Impressora", "Não imprime, fila travada"),
            ("VPN", "Senha e login bloqueados"),
            ("Rede", "Sem conexão de internet"),
        ]:
            body = dict(title=title, description=description, impact="Alto", urgency="Médio")
            expected = classify(**body)
            assert client.post("classify", json=body).raise_for_status().json() == expected
            ticket = client.post("tickets", json=body).raise_for_status().json()
            saved = client.get("tickets/" + ticket["id"]).raise_for_status().json()
            for key, value in expected.items():
                if key == "confidence":
                    # A coluna REAL do PostgreSQL usa precisão simples.
                    assert isclose(saved[key], value, rel_tol=1e-6)
                else:
                    assert saved[key] == value


if __name__ == "__main__":
    check()
