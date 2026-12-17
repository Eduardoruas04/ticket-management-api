import sqlite3
import unittest
from pathlib import Path

from api import service
from api.repository import Repository


class Lifecycle(unittest.TestCase):
    def setUp(self):
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        connection.executescript("PRAGMA foreign_keys=ON;"+Path("migrations/initial.sql").read_text())
        self.db = Repository(connection.execute)
        self.owner, self.other, self.tech, self.admin = [
            dict(id=str(i), role=role, email=f"test{i}@example.org")
            for i, role in enumerate(["Solicitante", "Solicitante", "Técnico", "Administrador"])]
        for user in [self.owner, self.other, self.tech, self.admin]:
            self.db.insert("users", dict(user, password_hash="disabled"))
        self.ticket = service.create(self.db, self.owner, dict(title="Impressora",
            description="Não imprime, fila travada", impact="Alto", urgency="Alto"))
        self.tid = self.ticket["id"]

    def test_routing(self):
        self.assertEqual(self.ticket["category"], "Impressoras")
        self.assertEqual(self.ticket["due_at"]-self.ticket["created_at"], 14400)
        changed = service.modify(self.db, self.tech, self.tid, dict(category="Redes",
            priority="Alta", status="Resolvido", assignee_id=self.tech["id"]))
        self.assertEqual(changed["department"], "Conectividade")
        self.assertFalse(changed["review"])
        self.assertIsNotNone(changed["resolved_at"])
        opened = service.modify(self.db, self.tech, self.tid, dict(status="Em análise"))
        self.assertIsNone(opened["resolved_at"])
        service.audit(self.db, self.owner, self.tid, "Comentário", {"message": "Teste"})
        self.assertEqual(len(self.db.all("SELECT * FROM events")), 4)
        service.remove(self.db, self.admin, self.tid)
        self.assertEqual(service.search(self.db, self.admin, {}), [])
        self.assertEqual(len(self.db.all("SELECT * FROM tickets")), 1)

    def test_access(self):
        with self.assertRaises(service.Problem):
            service.get(self.db, self.other, self.tid)
        with self.assertRaises(service.Problem):
            service.remove(self.db, self.tech, self.tid)
        with self.assertRaises(service.Problem):
            service.modify(self.db, self.owner, self.tid, {"status": "Resolvido"})
        for changes in [{}, {"id":"x"}, {"assignee_id":"0"}, {"category":"x"}]:
            with self.assertRaises(service.Problem):
                service.modify(self.db, self.tech, self.tid, changes)

    def test_search(self):
        self.assertFalse(service.search(self.db, self.other, {}, statistics=True))
        self.assertFalse(service.search(self.db, self.owner, {}, q="' OR 1=1 --"))
        self.assertTrue(service.search(self.db, self.tech, {"status":"Aberto"}, q="fila"))
        self.assertEqual(service.search(self.db, self.tech, {}, statistics=True)[0]["total"], 1)
        with self.assertRaises(service.Problem):
            service.search(self.db, self.tech, {}, sort="id;")

    def test_prediction_persisted_for_manual_review(self):
        from triage.inference import classify

        fields = dict(title="???", description="...", impact="Baixo", urgency="Médio")
        expected = classify(**fields)
        self.assertTrue(expected["review"])
        ticket = service.create(self.db, self.owner, fields)
        self.assertEqual({key: ticket[key] for key in expected}, expected)
        self.assertEqual(ticket["due_at"] - ticket["created_at"], 72 * 3600)
