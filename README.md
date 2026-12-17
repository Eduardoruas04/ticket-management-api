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

**Resultado local** • quatro testes exercitaram as regras de negócio com SQLite e o modelo incluído. A abertura do exemplo de impressora com impacto e urgência altos gerou prioridade crítica e prazo de quatro horas. A suíte HTTP requer as dependências e um banco migrado.

## Execução com Docker

Com Make, Python 3, Docker Engine e Compose v2, execute na raiz do clone.

~~~bash
make config  # gera .env uma vez, sem sobrescrever
make up
~~~

Abra [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Para encerrar preservando volumes, use `docker compose down`.

## Execução local

Use Python 3.12, venv e pip em Linux. Os testes de domínio usam a biblioteca padrão.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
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

**Limites e evolução** • o contador de requisições é local ao processo. Use controle compartilhado em múltiplas réplicas e configure proxy confiável, TLS, retenção de logs e limpeza de sessões expiradas antes de produção. A classificação é sintética. PostgreSQL, migrações, JWT, HTTP e publicação de imagem aguardam validação integrada.

## Validação local

Os quatro testes de domínio passaram. Cobertura parcial de 171/177 linhas (96,61%) em `api/service.py`, `api/repository.py`, `triage/domain.py` e `triage/inference.py`.

Em uma verificação adicional com SQLite em memória, o serviço gravou 2.319 chamados sintéticos do teste reservado e registrou 2.319 eventos de criação. Categoria, equipe, prioridade, confiança, revisão e versão coincidiram com o classificador independente em todos os casos. A verificação HTTP dessas rotas com PostgreSQL ainda está pendente.

Medição dos testes de domínio com `sys.monitoring` e linhas executáveis do módulo `trace` no CPython 3.14.4. A instalação completa em Python 3.12 e a cobertura com pytest-cov aguardam validação.

## Validação e contribuição

O fluxo [.github/workflows/ci.yml](.github/workflows/ci.yml) está configurado para push e pull request. Em pushes na main ou em tags v*, a publicação no GHCR usa o SHA do commit após os testes e a análise da imagem. A validação de containers e a captura da interface dependem de execução em ambiente com rede e Docker. Consulte [contribuição](CONTRIBUTING.md), [segurança](SECURITY.md) e [alterações](CHANGELOG.md).

Eduardo de Brito Ruas • Engenharia da Computação — Universidade de Brasília (UnB) • [MIT](LICENSE)
