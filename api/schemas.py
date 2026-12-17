from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

Level = Literal["Baixo", "Médio", "Alto"]
Status = Literal["Aberto", "Em análise", "Em atendimento", "Aguardando usuário", "Resolvido", "Encerrado"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Credentials(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=12, max_length=128)


class Refresh(Input):
    refresh_token: SecretStr = Field(max_length=2048)


class Ticket(Input):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=3, max_length=5000)
    impact: Level
    urgency: Level


class Patch(Input):
    status: Status | None = None
    category: str | None = Field(default=None, max_length=80)
    priority: Literal["Baixa", "Média", "Alta", "Crítica"] | None = None


class Assignment(Input):
    assignee_id: str = Field(min_length=32, max_length=32)


class Comment(Input):
    message: str = Field(min_length=1, max_length=2000)
