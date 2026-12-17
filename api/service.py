"""Autorização por chamado, SLA em horas corridas e auditoria."""
import json
import time
from typing import Any
from uuid import uuid4

from api.repository import Repository
from triage.domain import TEAMS
from triage.inference import classify

HOURS = {"Crítica": 4, "Alta": 8, "Média": 24, "Baixa": 72}
CLOSED = {"Resolvido", "Encerrado"}


class Problem(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


def require(user: dict, admin: bool = False) -> None:
    if user["role"] not in (["Administrador"] if admin else ["Administrador", "Técnico"]):
        raise Problem(403, "Permissão insuficiente")


def audit(db: Repository, user: dict, tid: str, action: str, changes: dict) -> None:
    db.insert("events", dict(id=uuid4().hex, actor_id=user["id"], ticket_id=tid,
                             action=action, detail=json.dumps(changes, ensure_ascii=False),
                             recorded_at=time.time_ns()//1000))


def present(row: dict) -> dict:
    row["overdue"] = (row["resolved_at"] or time.time()) > row["due_at"]
    row["review"] = bool(row["review"])
    return row


def create(db: Repository, user: dict, fields: dict) -> dict:
    prediction = classify(**fields)
    prediction["review"] = int(prediction["review"])
    now = int(time.time())
    tid = uuid4().hex
    row = dict(fields, **prediction, id=tid, created_at=now, owner_id=user["id"],
               status="Aberto", due_at=now+3600*HOURS[prediction["priority"]])
    db.insert("tickets", row)
    audit(db, user, tid, "Criação", prediction)
    return get(db, user, tid)


def get(db: Repository, user: dict, tid: str, lock: bool = False) -> dict:
    row = db.one("SELECT * FROM tickets WHERE id=:id AND deleted_at IS NULL"+
                 (db.lock if lock else ""), id=tid)
    if not row or (user["role"] == "Solicitante" and row["owner_id"] != user["id"]):
        raise Problem(404, "Chamado indisponível")
    return present(row)


def modify(db: Repository, user: dict, tid: str, changes: dict) -> dict:
    require(user)
    row = get(db, user, tid, True)
    if not changes or not changes.keys() <= {"status", "category", "assignee_id", "priority"}:
        raise Problem(422, "Alteração inválida")
    if "category" in changes:
        if changes["category"] not in TEAMS:
            raise Problem(422, "Categoria inválida")
        changes.update(department=TEAMS[changes["category"]], review=0)
    if "priority" in changes:
        changes["due_at"] = row["created_at"] + HOURS[changes["priority"]]*3600
    if "assignee_id" in changes:
        target = db.one("SELECT role FROM users WHERE id=:id", id=changes["assignee_id"])
        if not target or target["role"] == "Solicitante":
            raise Problem(422, "Responsável inválido")
    if "status" in changes:
        changes["resolved_at"] = (row["resolved_at"] or int(time.time())) if changes["status"] in CLOSED else None
    db.update(tid, changes)
    audit(db, user, tid, "Atualização", {k: [row[k], v] for k,v in changes.items()})
    return get(db, user, tid)


def remove(db: Repository, user: dict, tid: str) -> None:
    require(user, True)
    get(db, user, tid, True)
    db.update(tid, {"deleted_at": int(time.time())})
    audit(db, user, tid, "Exclusão", {})


def search(db: Repository, user: dict, filters: dict, q: str = "", sort: str = "created_at",
           limit: int = 30, offset: int = 0, statistics: bool = False, desc: bool = True) -> list[dict]:
    where = ["deleted_at IS NULL"]
    args: dict[str, Any] = {}
    if user["role"] == "Solicitante":
        where.append("owner_id=:uid")
        args["uid"] = user["id"]
    for key in ("status", "priority", "category", "assignee_id"):
        if filters.get(key):
            where.append(f"{key}=:{key}")
            args[key] = filters[key]
    if q:
        where.append("(lower(title) LIKE lower(:q) OR lower(description) LIKE lower(:q))")
        args["q"] = "%"+q+"%"
    clause = " FROM tickets WHERE "+" AND ".join(where)
    if statistics:
        return db.all("SELECT status,count(*) AS total, sum(CASE WHEN coalesce(resolved_at,:now)>due_at THEN 1 ELSE 0 END) AS late"+
                      clause+" GROUP BY status", now=int(time.time()), **args)
    if sort not in {"created_at", "due_at", "status"}:
        raise Problem(422, "Ordenação inválida")
    direction = "DESC" if desc else "ASC"
    rows = db.all("SELECT *"+clause+f" ORDER BY {sort} {direction},id LIMIT :n OFFSET :o",
                  n=limit, o=offset, **args)
    return [present(row) for row in rows]
