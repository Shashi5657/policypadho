import json

import psycopg
import pytest
from fastapi.testclient import TestClient

from policypadho import api, limits, store
from policypadho.api import app, default_llm
from policypadho.guard import DocumentCheck


class FakeLLM:
    """Stands in for the AI, so tests are free, fast and always give the same result."""

    provider = "fake"

    def __init__(self, *, kind="health_insurance", answer=None):
        self.kind, self.answer, self.calls = kind, answer, []

    def ask(self, *, system, user, reply_type, max_tokens, effort="low"):
        self.calls.append((reply_type.__name__, user))
        if reply_type is DocumentCheck:
            return DocumentCheck(kind=self.kind)
        return self.answer(user)

    def stream(self, *, system, user, max_tokens, effort="low"):
        text = json.dumps(self.answer(user).model_dump())
        for end in range(20, len(text) + 20, 20):
            yield text[:end]


@pytest.fixture(scope="session")  # checked once, not once per test
def database():
    try:
        store.create_tables()
    except psycopg.OperationalError:
        pytest.skip("database is not running (docker compose up -d --wait)")


@pytest.fixture
def make_client(database, monkeypatch):
    """Every test gets its own network address, so limits of one test do not affect another."""
    import uuid

    address = f"test-{uuid.uuid4()}"
    llm = FakeLLM()
    app.dependency_overrides[default_llm] = lambda: llm
    monkeypatch.setattr(limits, "FREE_QUESTIONS_TOTAL", 10_000)
    monkeypatch.setattr(api, "CLIENT_IP_HEADER", "x-test-ip")
    clients = []

    def make(answer=None):
        llm.answer = answer or llm.answer
        client = TestClient(app, headers={"X-Test-Ip": address})
        client.__enter__()
        clients.append(client)
        return client

    before = limits.used_today("total")
    yield make
    for client in clients:
        client.__exit__(None, None, None)
    with store.connect() as conn:  # tests must not use up today's real free questions
        conn.execute("UPDATE usage SET count = %s WHERE day = current_date AND key = 'total'", (before,))
        conn.execute("DELETE FROM usage WHERE key LIKE %s", (f"%{limits.network_key(address)}",))
    app.dependency_overrides.clear()
