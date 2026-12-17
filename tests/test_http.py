"""Exercita banco migrado e exclusivo para testes."""
import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text

from api.database import engine
from api.main import app

ROOT = "/api/v1"


def test_http():
    client = TestClient(app)
    assert client.get("/health").is_success and client.get("/ready").is_success
    credentials = dict(email=uuid4().hex+"@example.org", password=secrets.token_hex(20))
    assert client.post(ROOT+"/auth/register", json=dict(credentials, role="Administrador")).status_code == 422
    account = client.post(ROOT+"/auth/register", json=credentials)
    assert account.status_code == 201
    uid = account.json()["id"]
    assert client.post(ROOT+"/auth/register", json=credentials).status_code == 409
    tokens = client.post(ROOT+"/auth/login", json=credentials).json()
    refresh = {"refresh_token":tokens["refresh_token"]}
    assert client.post(ROOT+"/auth/refresh", json=refresh).is_success
    assert client.post(ROOT+"/auth/refresh", json=refresh).status_code == 401
    client.headers.update(Authorization="Bearer "+tokens["access_token"])
    assert client.get(ROOT+"/users/me").json()["id"] == uid
    assert client.get(ROOT+"/users").status_code == 403
    body = dict(title="VPN", description="Senha e login bloqueados", impact="Alto", urgency="Médio")
    prediction = client.post(ROOT+"/classify", json=body)
    assert prediction.is_success
    path = ROOT+"/tickets"
    row = client.post(path, json=body).json()
    for key in ("category", "department", "priority", "review", "version"):
        assert row[key] == prediction.json()[key]
    assert row["priority"] == "Alta"
    assert client.get(path, params={"q":"login"}).json()
    path += "/"+row["id"]
    assert client.get(path).is_success
    assert client.post(path+"/comments", json={"message":"Teste"}).status_code == 201
    assert client.delete(path).status_code == 403
    with engine.begin() as conn:
        conn.execute(text("UPDATE users SET role='Administrador' WHERE id=:id"), {"id":uid})
    assert client.get(ROOT+"/users").is_success
    assert client.post(path+"/assign", json=dict(assignee_id=uid)).is_success
    assert client.patch(path, json=dict(category="Redes", status="Resolvido")).is_success
    assert len(client.get(path+"/history").json()) == 4
    assert client.get(ROOT+"/statistics").is_success
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
