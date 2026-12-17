"""Regras de roteamento e vocabulário de atendimento."""
import re
import unicodedata

TEAMS = {
    "Hardware": "Suporte de campo", "Software": "Aplicativos",
    "Redes": "Conectividade", "Segurança da Informação": "Segurança",
    "Acesso e autenticação": "Identidades", "Impressoras": "Impressão",
    "Correio eletrônico": "Mensageria", "Sistemas corporativos": "Aplicações de negócio",
    "Banco de dados": "DBA", "Telefonia": "Comunicação unificada",
}
LEVELS = ["Baixo", "Médio", "Alto"]
PRIORITIES = ["Baixa", "Média", "Alta", "Crítica"]
STOP = set("a o os as e de da do dos das na no um uma com em pra por que ao para".split())


def priority(impact: str, urgency: str) -> str:
    """Apenas dois níveis altos geram prioridade crítica."""
    return PRIORITIES[[[0, 0, 1], [0, 1, 2], [1, 2, 3]][LEVELS.index(impact)][LEVELS.index(urgency)]]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    tokens = re.findall(r"[a-z0-9]+(?:[.+#/-][a-z0-9+#]+)*", text)
    return " ".join(word for word in tokens if word not in STOP)
