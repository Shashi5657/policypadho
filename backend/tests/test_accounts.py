import uuid

import pytest
from sample_pdfs import RESUME, SAMPLE_POLICY, make_pdf
from test_api import knee_answer

from policypadho import accounts, library, settings, store
from policypadho.answers import Answer

PASSWORD = "a long test password"


@pytest.fixture
def client(make_client):
    return make_client(knee_answer)


@pytest.fixture
def email():
    email = f"{uuid.uuid4()}@example.com"
    yield email
    with store.connect() as conn:
        conn.execute("DELETE FROM users WHERE email = %s", (email,))


@pytest.fixture
def policy_id(database):
    from policypadho.clauses import split_into_chunks
    from policypadho.embeddings import embed_chunks
    from policypadho.pdf_reader import read_pages

    chunks = split_into_chunks(read_pages(make_pdf(SAMPLE_POLICY)))
    document_id, _ = store.save_document(
        title=f"Test {uuid.uuid4()}", insurer="Test Insurer", category="health", page_count=5,
        chunks=chunks, vectors=embed_chunks(chunks),
    )
    yield str(document_id)
    library.delete_policy(document_id)


def sign_up(client, email):
    return client.post("/sign-up", json={"email": email, "password": PASSWORD})


def ask(client, policy_id, **headers):
    return client.post(
        f"/documents/{policy_id}/ask", json={"question": "Is knee surgery covered?"}, headers=headers
    )


def test_sign_up_sign_out_and_sign_in(client, email):
    assert client.get("/me").json() is None
    response = sign_up(client, email)
    assert response.status_code == 201
    assert "HttpOnly" in response.headers["set-cookie"]
    assert client.get("/me").json()["email"] == email
    client.post("/sign-out")
    assert client.get("/me").json() is None
    assert client.post("/sign-in", json={"email": email.upper(), "password": PASSWORD}).status_code == 200
    assert client.get("/me").json()["email"] == email


def test_wrong_password_and_unknown_email_look_the_same(client, email):
    sign_up(client, email)
    wrong = client.post("/sign-in", json={"email": email, "password": "not the password"})
    unknown = client.post("/sign-in", json={"email": f"x{email}", "password": "not the password"})
    assert wrong.status_code == unknown.status_code == 400
    assert wrong.json() == unknown.json()


def test_password_is_stored_as_a_hash(client, email):
    sign_up(client, email)
    with store.connect() as conn:
        saved = conn.execute("SELECT password_hash FROM users WHERE email = %s", (email,)).fetchone()
    assert PASSWORD not in saved["password_hash"] and "argon2id" in saved["password_hash"]


def test_guessing_passwords_is_stopped(client, email):
    sign_up(client, email)
    codes = [
        client.post("/sign-in", json={"email": email, "password": "wrong"}).status_code for _ in range(11)
    ]
    assert codes == [400] * 10 + [429]


def test_favourites_need_an_account_and_are_personal(client, email, policy_id):
    assert client.put(f"/favourites/{policy_id}").status_code == 401
    sign_up(client, email)
    client.put(f"/favourites/{policy_id}")
    client.put(f"/favourites/{policy_id}")  # twice is fine
    assert client.get("/me").json()["favourites"] == [policy_id]
    client.delete(f"/favourites/{policy_id}")
    assert client.get("/me").json()["favourites"] == []


def test_visitor_gets_two_questions_and_an_account_gets_more(client, email, policy_id):
    assert [ask(client, policy_id).status_code for _ in range(3)] == [200, 200, 429]
    assert client.get("/questions-left").json() == {"left": 0}
    sign_up(client, email)
    assert client.get("/questions-left").json() == {"left": settings.FREE_QUESTIONS_USER}
    assert ask(client, policy_id).status_code == 200


def test_own_key_has_no_limit_and_is_only_sent_to_a_known_provider(client, policy_id, monkeypatch):
    from conftest import FakeLLM

    from policypadho import api

    used = []
    monkeypatch.setattr(
        api, "visitor_llm", lambda provider, key: used.append((provider, key)) or FakeLLM(answer=knee_answer)
    )
    headers = {"X-AI-Provider": "groq", "X-AI-Key": "visitor-key"}
    assert [ask(client, policy_id, **headers).status_code for _ in range(4)] == [200] * 4
    assert used == [("groq", "visitor-key")] * 4


def test_unknown_provider_is_refused(client, policy_id):
    response = ask(client, policy_id, **{"X-AI-Provider": "https://evil.example", "X-AI-Key": "k"})
    assert response.status_code == 503


def test_ready_answer_is_free(client, policy_id):
    question = "Is knee surgery covered?"
    library.save_ready_answer(uuid.UUID(policy_id), question, Answer("answered", "Saved").__dict__)
    assert [ask(client, policy_id).json()["summary"] for _ in range(4)] == ["Saved"] * 4
    assert client.get(f"/policies/{policy_id}").json()["ready_questions"] == [question]


def test_replacing_a_policy_keeps_its_id(database, policy_id):
    old = store.get_document(uuid.UUID(policy_id))
    new_id, _ = store.save_document(
        title=old["title"], insurer=old["insurer"], category="health", page_count=9, chunks=[], vectors=[]
    )
    assert str(new_id) == policy_id
    assert store.get_document(new_id)["page_count"] == 9


def test_admin_area_is_closed_to_others(client, email, policy_id):
    calls = [("GET", "/admin"), ("POST", "/admin/policies"), ("DELETE", f"/admin/policies/{policy_id}"),
             ("PUT", "/admin/insurers/X")]
    assert [client.request(m, p, json={}).status_code for m, p in calls] == [401] * 4
    sign_up(client, email)
    assert [client.request(m, p, json={}).status_code for m, p in calls] == [403] * 4


def test_admin_adds_a_policy_and_a_contact(client, email):
    sign_up(client, email)
    accounts.make_admin(email)
    insurer = f"Insurer {uuid.uuid4()}"

    def add(pages):
        return client.post(
            "/admin/policies", data={"insurer": insurer, "title": "Plan"},
            files={"file": ("../../evil.pdf", make_pdf(pages))},
        )

    assert add(RESUME).status_code == 422
    assert insurer not in [p["insurer"] for p in client.get("/policies").json()]
    document_id = add(SAMPLE_POLICY).json()["id"]
    assert client.get(f"/policies/{document_id}/pdf").content == make_pdf(SAMPLE_POLICY)
    assert client.get(f"/policies/{document_id}").json()["has_pdf"]

    bad = client.put(f"/admin/insurers/{insurer}", json={"website": "javascript:alert(1)"})
    assert bad.status_code == 422
    client.put(f"/admin/insurers/{insurer}", json={"website": "https://insurer.example", "helpline": "1800"})
    assert client.get(f"/policies/{document_id}").json()["contact"]["helpline"] == "1800"

    assert client.delete(f"/admin/policies/{document_id}").status_code == 204
    assert client.get(f"/policies/{document_id}").status_code == 404
    with store.connect() as conn:
        conn.execute("DELETE FROM insurers WHERE name = %s", (insurer,))


def test_a_faked_address_does_not_count_as_a_new_network(client, policy_id, monkeypatch):
    from policypadho import limits

    monkeypatch.setattr(limits, "FREE_QUESTIONS_NETWORK", 1)
    codes = []
    for n in range(2):
        client.cookies.clear()  # a "new" visitor each time
        codes.append(ask(client, policy_id, **{"X-Forwarded-For": f"10.0.0.{n}"}).status_code)
    assert codes == [200, 429]
