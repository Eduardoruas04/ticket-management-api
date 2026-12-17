"""JWT de curta duração e renovação de uso único."""
import os
import time
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from api.repository import Repository

SECRET = os.environ["JWT_SECRET"]
if len(SECRET.encode()) < 32:
    raise RuntimeError("Configure JWT_SECRET com pelo menos 32 bytes")
hasher = PasswordHasher()
fake_hash = hasher.hash(uuid4().hex)


def verify(db: Repository, email: str, password: str) -> str | None:
    user = db.one("SELECT * FROM users WHERE email=:email", email=email)
    try:
        hasher.verify(user["password_hash"] if user else fake_hash, password)
    except VerificationError:
        return None
    return user["id"] if user else None


def issue(db: Repository, uid: str) -> dict:
    now = int(time.time())
    tokens = {"token_type": "bearer"}
    for kind, duration in [("access", 900), ("refresh", 604800)]:
        jti = uuid4().hex
        payload = dict(sub=uid, kind=kind, jti=jti, iat=now, exp=now+duration)
        tokens[kind+"_token"] = jwt.encode(payload, SECRET, algorithm="HS256")
        if kind == "refresh":
            db.insert("sessions", dict(id=jti, user_id=uid, expires=now+duration))
    return tokens


def identity(db: Repository, token: str, kind: str) -> dict | None:
    try:
        body = jwt.decode(token, SECRET, algorithms=["HS256"],
                          options={"require": ["exp", "sub", "kind", "jti", "iat"]})
    except jwt.InvalidTokenError:
        return None
    if body["kind"] != kind:
        return None
    if kind == "refresh":
        result = db.execute("DELETE FROM sessions WHERE id=:id AND user_id=:uid AND expires>:now",
                            dict(id=body["jti"], uid=body["sub"], now=int(time.time())))
        if result.rowcount != 1:
            return None
    return db.one("SELECT id,email,role FROM users WHERE id=:uid", uid=body["sub"])
