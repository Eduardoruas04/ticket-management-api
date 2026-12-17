# Central • API de chamados

![Python](https://img.shields.io/badge/Python-3.12-315a80) [![MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-00796b)](LICENSE)

API para registrar, distribuir e acompanhar solicitações de suporte. A classificação automática é revista pela equipe, com fila por responsável, prazo e histórico de alterações.

~~~mermaid
flowchart LR
 C[Cliente] --> F[FastAPI e Pydantic]
 F --> A[JWT e Argon2]
 F --> S[Serviço de chamados]
 S --> I[Triagem 1.0.0]
 S --> R[Repositório SQLAlchemy] --> P[(PostgreSQL)]
~~~

**Resultado local** • quatro testes exercitaram as regras de negócio com SQLite e o modelo incluído. A abertura do exemplo de impressora com impacto e urgência altos gerou prioridade crítica e prazo de quatro horas.

## Execução com Docker

Com Make, Python 3, Docker Engine e Compose v2, execute na raiz do clone.

~~~bash
make config  # gera .env uma vez, sem sobrescrever
make up
~~~

Abra [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Para encerrar preservando volumes, use `docker compose down`.

## Execução local

Use uv e Make em Linux. Os testes de domínio usam a biblioteca padrão.

~~~bash
uv venv --python 3.12 --seed .venv312
source .venv312/bin/activate
make install
make test
export DATABASE_URL='postgresql+psycopg://localhost/helpdesk'  # configure autenticação local do PostgreSQL
export JWT_SECRET=$(openssl rand -hex 48)
alembic upgrade head
python3 -m api.seed
make run
~~~

## Demonstração e estrutura

O banco local helpdesk deve existir. Use um banco dedicado e credenciais de desenvolvimento. Para criar contas após iniciar o Compose, execute `docker compose exec app python -m api.seed` uma vez. As senhas são solicitadas no terminal. Abra o Swagger, faça login, copie access_token em Authorize e use POST /api/v1/tickets. Consulte [contratos, exemplos e implantação](docs/api.md).

**Arquivos** • api/main.py publica as rotas e trata erros. schemas.py valida entradas, auth.py controla tokens, database.py abre transações, repository.py concentra SQL e service.py aplica políticas. migrations/ versiona o esquema com Alembic. triage/ inclui o classificador portátil. tests/test_http.py cobre o fluxo integrado. Rode `python3 -m pytest --cov=api --cov=triage` apenas em banco descartável migrado com JWT_SECRET definido.

**Limites e evolução** • o contador de requisições é local ao processo. Use controle compartilhado em múltiplas réplicas e configure proxy confiável, TLS, retenção de logs e limpeza de sessões expiradas antes de produção. A classificação é sintética.

## Validação local

Python 3.12.16 no Ubuntu, com pytest-cov e Docker Compose. Os cinco testes passaram com 346 de 380 instruções cobertas (91,05%) em `api/` e `triage/`. O Alembic executou upgrade, downgrade até a base e novo upgrade em PostgreSQL 16 descartável. O teste HTTP cobre cadastro, autenticação JWT, uso único do refresh token, permissões, classificação, criação, comentários, histórico e exclusão de chamados.

A verificação HTTP no container confirmou o login imediatamente após o cadastro e comparou três chamados (impressora, VPN e rede) com o [classificador independente](https://github.com/Eduardoruas04/intelligent-ticket-classifier).

![Captura da aplicação em Chromium](docs/interface.png)

## Validação e contribuição

O fluxo [.github/workflows/ci.yml](.github/workflows/ci.yml) está configurado para push e pull request. Em pushes na main ou em tags v*, a publicação no GHCR usa o SHA do commit após os testes e a análise da imagem. Consulte [contribuição](CONTRIBUTING.md), [segurança](SECURITY.md) e [alterações](CHANGELOG.md).

Eduardo de Brito Ruas • Engenharia da Computação — Universidade de Brasília (UnB) • [MIT](LICENSE)
