# Contrato e operação
Prefixo /api/v1. Swagger em /docs e contrato em /openapi.json. GET /health informa vida e GET /ready consulta o esquema e carrega o modelo em cache.

~~~mermaid
erDiagram
 users ||--o{ sessions : renova
 users ||--o{ tickets : solicita
 users o|--o{ tickets : atende
 tickets ||--o{ events : registra
 users ||--o{ events : atua
~~~

IDs são UUIDs hexadecimais. users contém email único, password_hash Argon2 e role. sessions contém o identificador de renovação e expires. tickets armazena os campos de entrada, owner_id, assignee_id, status, previsão, prazo, resolução e exclusão em segundos Unix. events grava autor, ação, detalhes JSON e horário em microssegundos Unix. Comentários são eventos e aparecem no histórico.

Cadastro sempre cria Solicitante. Técnico e Administrador consultam a fila global, listam usuários, atribuem responsáveis e revisam status, prioridade e categoria. Apenas Administrador exclui. Solicitante consulta, comenta e vê histórico de seus próprios chamados. Estatísticas seguem o mesmo escopo. A conta do banco também é privilegiada, mantenha o banco isolado.

## Exemplo com curl e jq
Use apenas em desenvolvimento local e substitua o e-mail para cada execução.

~~~bash
root=http://127.0.0.1:8000/api/v1
read -rs -p "Senha de demonstração com pelo menos 12 caracteres " password
body=$(printf '%s' "$password" | jq -Rs '{email:"demo@example.org",password:.}')
unset password
curl -fsS "$root/auth/register" --json "$body"
token=$(curl -fsS "$root/auth/login" --json "$body" | jq -r .access_token)
unset body
curl -fsS "$root/tickets" -H "Authorization: Bearer $token" --json '{"title":"Impressora","description":"Fila travada","impact":"Alto","urgency":"Alto"}'
curl -fsS "$root/tickets?q=fila&sort=due_at&desc=false&limit=10&offset=0" -H "Authorization: Bearer $token"
unset token
~~~

|Método e caminho|Uso|
|---|---|
|POST /auth/register, /auth/login|email e password de 12 a 128 caracteres|
|POST /auth/refresh|refresh_token de uso único, válido por sete dias. Acesso dura 15 minutos|
|GET /users/me, /users|Perfil atual e listagem paginada|
|POST /classify, /tickets|Mesma entrada do exemplo. O primeiro só prevê|
|GET /tickets, /tickets/{id}|Filtros status, priority, category, assignee_id, q. Ordem created_at, due_at ou status|
|PATCH /tickets/{id}|status, category ou priority. Correção de categoria altera equipe e remove revisão. Confiança original é preservada|
|POST /tickets/{id}/assign|assignee_id de integrante da equipe|
|POST /tickets/{id}/comments|message de até 2.000 caracteres|
|GET /tickets/{id}/history|Eventos em ordem cronológica|
|DELETE /tickets/{id}|Marca deleted_at, mantém auditoria|
|GET /statistics|Contagem por situação e atrasos|

Prazo em horas corridas desde a criação, na ordem crítica, alta, média e baixa, de 4, 8, 24 e 72 horas. Esperar usuário não pausa o relógio. Resolver ou encerrar registra o horário, reabrir restaura o prazo original. O esquema permite transições livres entre os seis estados por funcionários. A busca usa LIKE com curingas. Limites por IP por minuto de 15 para autenticação e 120 para outras rotas.

## Operação
Use origens separadas por vírgula em CORS_ORIGINS, chave aleatória JWT_SECRET e DATABASE_URL para PostgreSQL com psycopg. O Compose vincula a porta ao host local. Execute o seed apenas em demonstrações. Faça backup antes de qualquer reversão. A primeira reversão remove as tabelas. A cópia de triage é autossuficiente e inclui verificação SHA-256. Troque pesos, checksum, normalizador e matriz em conjunto após validar a origem e os testes.

A CI testa upgrade, downgrade e upgrade em banco descartável, valida a imagem e envia o mesmo artefato aprovado ao GHCR em main ou tags v*. Proteja main e tags no GitHub. Para homologação, defina a variável de repositório STAGING_ENABLED como true, proteja o environment staging e configure nele o segredo STAGING_HOOK e a variável STAGING_READY. O receptor HTTPS precisa aceitar POST com sha e implantar a imagem dessa revisão. A consulta de prontidão testa disponibilidade, sem confirmar a revisão implantada.

Origem do modelo em intelligent-ticket-classifier no commit 395e68ec6f8b78f686a70e494a5b2fb3591d7405. SHA-256 do JSON 63f07d42892631645490089da33e001d85e241784ac52a0d5f44cb27630367ad.
