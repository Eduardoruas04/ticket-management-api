CREATE TABLE users (
 id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('Administrador','Técnico','Solicitante'))
);
CREATE TABLE sessions (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires BIGINT NOT NULL
);
CREATE TABLE tickets (
 id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES users(id),
 assignee_id TEXT REFERENCES users(id), title TEXT NOT NULL, description TEXT NOT NULL,
 impact TEXT NOT NULL, urgency TEXT NOT NULL, category TEXT NOT NULL, department TEXT NOT NULL,
 confidence REAL NOT NULL CHECK(confidence BETWEEN 0 AND 1), version TEXT NOT NULL,
 review INTEGER NOT NULL CHECK(review IN (0,1)), priority TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('Aberto','Em análise','Em atendimento','Aguardando usuário','Resolvido','Encerrado')),
 created_at BIGINT NOT NULL, due_at BIGINT NOT NULL, resolved_at BIGINT, deleted_at BIGINT
);
CREATE INDEX ix_visibility ON tickets(owner_id,deleted_at,created_at);
CREATE INDEX ix_queue ON tickets(status,assignee_id,due_at);
CREATE TABLE events (
 id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL REFERENCES tickets(id),
 actor_id TEXT NOT NULL REFERENCES users(id), action TEXT NOT NULL,
 detail TEXT NOT NULL, recorded_at BIGINT NOT NULL
);
CREATE INDEX ix_history ON events(ticket_id,recorded_at);
