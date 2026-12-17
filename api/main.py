import json
import logging
import os
import time
from collections import Counter
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError

from api import auth, schemas, service
from api.database import database
from api.repository import Repository
from api.service import Problem
from triage.inference import classify, load

app = FastAPI(title="Central de chamados", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "").split(","),
                   allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])
router = APIRouter(prefix="/api/v1")
DB = Annotated[Repository, Depends(database, scope="function")]
counts: Counter = Counter()
window = 0
logger = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def throttle(request: Request, call_next):
    global window
    current = int(time.monotonic()//60)
    if current != window:
        counts.clear()
        window = current
    login = request.url.path.startswith("/api/v1/auth/")
    key = (request.client.host if request.client else "local", login)
    counts[key] += 1
    if counts[key] > (15 if login else 120):
        return JSONResponse({"detail": "Limite por minuto atingido"}, 429)
    try:
        response = await call_next(request)
    except Exception as error:
        logger.error(json.dumps({"event": "failure", "type": type(error).__name__}))
        return JSONResponse({"detail": "Falha interna"}, 500)
    logger.info(json.dumps({"method": request.method, "status": response.status_code,
                            "route": getattr(request.scope.get("route"), "path", "")}))
    return response


@app.exception_handler(Problem)
async def problem_handler(request: Request, error: Problem) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": "Confira campos, tipos e limites no Swagger."}, status_code=422)


def current_user(db: DB, credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]) -> dict:
    user = auth.identity(db, credentials.credentials, "access")
    if not user:
        raise Problem(401, "Token inválido")
    return user


User = Annotated[dict, Depends(current_user)]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready(db: DB) -> dict:
    try:
        db.all("SELECT id FROM tickets LIMIT 1")
        return {"model": load()["version"], "status": "ok"}
    except Exception:
        raise Problem(503, "Serviço indisponível") from None


@router.post("/auth/register", status_code=201)
def register(body: schemas.Credentials, db: DB) -> dict:
    user = dict(id=uuid4().hex, email=body.email.lower(), role="Solicitante")
    try:
        db.insert("users", dict(user, password_hash=auth.hasher.hash(body.password.get_secret_value())))
    except IntegrityError:
        raise Problem(409, "Cadastro indisponível") from None
    return user


@router.post("/auth/login")
def login(body: schemas.Credentials, db: DB) -> dict:
    uid = auth.verify(db, body.email.lower(), body.password.get_secret_value())
    if not uid:
        raise Problem(401, "Credenciais inválidas")
    return auth.issue(db, uid)


@router.post("/auth/refresh")
def refresh(body: schemas.Refresh, db: DB) -> dict:
    user = auth.identity(db, body.refresh_token.get_secret_value(), "refresh")
    if not user:
        raise Problem(401, "Renovação inválida")
    return auth.issue(db, user["id"])


@router.get("/users/me")
def me(user: User) -> dict:
    return user


@router.get("/users")
def users(db: DB, user: User, limit: int = Query(30, ge=1, le=100),
          offset: int = Query(0, ge=0)) -> list[dict]:
    service.require(user)
    return db.all("SELECT id,email,role FROM users ORDER BY email LIMIT :n OFFSET :o", n=limit, o=offset)


@router.post("/classify")
def classify_ticket(body: schemas.Ticket, user: User) -> dict:
    return classify(**body.model_dump())


@router.post("/tickets", status_code=201)
def create(body: schemas.Ticket, db: DB, user: User) -> dict:
    return service.create(db, user, body.model_dump())


@router.get("/tickets")
def listing(db: DB, user: User, status: str = "", category: str = "", priority: str = "",
            assignee_id: str = "", q: str = Query("", max_length=200), sort: str = "created_at",
            desc: bool = True, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)) -> list[dict]:
    filters = dict(status=status, category=category, priority=priority, assignee_id=assignee_id)
    return service.search(db, user, filters, q, sort, limit, offset, desc=desc)


@router.get("/tickets/{id}")
def detail(id: str, db: DB, user: User) -> dict:
    return service.get(db, user, id)


@router.patch("/tickets/{id}")
def patch(id: str, body: schemas.Patch, db: DB, user: User) -> dict:
    return service.modify(db, user, id, body.model_dump(exclude_none=True))


@router.delete("/tickets/{id}", status_code=204, response_model=None)
def delete(id: str, db: DB, user: User) -> None:
    service.remove(db, user, id)


@router.post("/tickets/{id}/assign")
def assign(id: str, body: schemas.Assignment, db: DB, user: User) -> dict:
    return service.modify(db, user, id, body.model_dump())


@router.post("/tickets/{id}/comments", status_code=201)
def comment(id: str, body: schemas.Comment, db: DB, user: User) -> dict:
    service.get(db, user, id, True)
    service.audit(db, user, id, "Comentário", body.model_dump())
    return body.model_dump()


@router.get("/tickets/{id}/history")
def history(id: str, db: DB, user: User) -> list[dict]:
    service.get(db, user, id)
    events = db.all("SELECT * FROM events WHERE ticket_id=:id ORDER BY recorded_at,id", id=id)
    for event in events:
        event["detail"] = json.loads(event["detail"])
    return events


@router.get("/statistics")
def statistics(db: DB, user: User) -> list[dict]:
    return service.search(db, user, {}, statistics=True)


app.include_router(router)
