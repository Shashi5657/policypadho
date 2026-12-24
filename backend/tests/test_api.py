"""The whole path with a real database and real embeddings; only the AI is fake."""

import json
import re

import pytest
from sample_pdfs import RESUME, SAMPLE_POLICY, make_pdf

from policypadho import store
from policypadho.answers import ModelAnswer, ModelPoint


def knee_answer(prompt: str) -> ModelAnswer:
    """Answers like a good AI would, but only from excerpts the search really found."""
    def excerpt_with(words):
        parts = re.split(r"\[Excerpt (\d+)\]", prompt)
        return next(int(n) for n, text in zip(parts[1::2], parts[2::2]) if words in " ".join(text.split()))

    limit, wait = "covered up to INR 2,00,000", "excluded until the expiry of 24 months"
    return ModelAnswer(list_check="none", status="answered", summary="Yes, after 24 months.", points=[
        ModelPoint(kind="limit", text="Up to INR 2,00,000.", excerpt=excerpt_with(limit), quote=limit),
        ModelPoint(kind="waiting_period", text="Wait 24 months.", excerpt=excerpt_with(wait), quote=wait),
    ])


@pytest.fixture
def client(make_client):
    return make_client(knee_answer)


@pytest.fixture
def uploaded(client):
    response = client.post("/uploads", files={"file": ("policy.pdf", make_pdf(SAMPLE_POLICY))})
    assert response.status_code == 201, response.text
    body = response.json()
    yield body
    client.delete(f"/uploads/{body['id']}", headers={"X-Upload-Token": body["token"]})


def ask(client, document_id, token=None):
    headers = {"X-Upload-Token": token} if token else {}
    return client.post(
        f"/documents/{document_id}/ask", json={"question": "Is knee surgery covered?"}, headers=headers
    )


def test_answer_combines_benefit_and_waiting_period_from_different_pages(client, uploaded):
    points = ask(client, uploaded["id"], uploaded["token"]).json()["points"]
    assert [(p["page"], p["clause"]) for p in points] == [
        (2, "Section C. Benefits > 3.2 Joint Replacement Surgery"),
        (4, "Section E. Waiting Periods > 5.2 Specified Disease Waiting Period"),
    ]


def test_upload_is_private(client, uploaded):
    assert ask(client, uploaded["id"]).status_code == 404
    assert ask(client, uploaded["id"], "wrong-token").status_code == 404
    assert uploaded["id"] not in [p["id"] for p in client.get("/policies").json()]


def test_deleted_upload_is_gone(client, uploaded):
    headers = {"X-Upload-Token": uploaded["token"]}
    assert client.delete(f"/uploads/{uploaded['id']}").status_code == 404
    assert client.delete(f"/uploads/{uploaded['id']}", headers=headers).status_code == 204
    assert ask(client, uploaded["id"], uploaded["token"]).status_code == 404
    with store.connect() as conn:
        row = conn.execute("SELECT count(*) AS n FROM chunks WHERE document_id = %s", (uploaded["id"],))
        assert row.fetchone()["n"] == 0


def test_expired_upload_cannot_be_read_and_is_cleaned_up(client, uploaded):
    with store.connect() as conn:
        conn.execute("UPDATE documents SET expires_at = now() WHERE id = %s", (uploaded["id"],))
    assert ask(client, uploaded["id"], uploaded["token"]).status_code == 404
    assert store.delete_expired_uploads() == 1


def test_non_insurance_upload_is_rejected_and_not_saved(client):
    def count():
        with store.connect() as conn:
            return conn.execute("SELECT count(*) AS n FROM documents").fetchone()["n"]

    before = count()
    response = client.post("/uploads", files={"file": ("policy.pdf", make_pdf(RESUME))})
    assert response.status_code == 422
    assert "does not look like an insurance document" in response.json()["detail"]
    assert count() == before


def test_question_length_is_limited(client, uploaded):
    response = client.post(
        f"/documents/{uploaded['id']}/ask", json={"question": "x" * 501},
        headers={"X-Upload-Token": uploaded["token"]},
    )
    assert response.status_code == 422


def test_uploaded_policy_has_no_public_page_or_pdf(client, uploaded):
    assert client.get(f"/policies/{uploaded['id']}").status_code == 404
    assert client.get(f"/policies/{uploaded['id']}/pdf").status_code == 404


def test_stream_sends_checked_points_before_the_final_answer(client, uploaded):
    response = client.post(
        f"/documents/{uploaded['id']}/ask/stream", json={"question": "Is knee surgery covered?"},
        headers={"X-Upload-Token": uploaded["token"]},
    )
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [e["type"] for e in events] == ["searching", "reading", "point", "point", "answer"]
    assert [e["point"]["page"] for e in events[2:4]] == [2, 4]
    assert events[-1]["answer"]["points"] == [e["point"] for e in events[2:4]]
