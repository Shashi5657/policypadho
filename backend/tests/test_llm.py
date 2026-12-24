"""Checks what is sent to the provider, without using the internet."""

import json
from types import SimpleNamespace

import httpx
import openai
import pytest

from policypadho import llm, settings
from policypadho.errors import LLMError
from policypadho.guard import DocumentCheck

GOOD = '{"kind": "health_insurance"}'


def bad_request(code):
    response = httpx.Response(400, request=httpx.Request("POST", "http://test"))
    return openai.BadRequestError("wrong label", response=response, body={"code": code})


@pytest.fixture
def provider(monkeypatch):
    """A fake OpenAI client. `replies` are given in order; `sent` records every request."""
    fake = SimpleNamespace(replies=[GOOD], sent=[], base_url=None)

    def create(**request):
        fake.sent.append(request)
        reply = fake.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])

    def client(**options):
        fake.base_url = options["base_url"]
        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    monkeypatch.setattr(llm.openai, "OpenAI", client)
    return fake


def ask():
    return llm.default_llm().ask(system="s", user="u", reply_type=DocumentCheck, max_tokens=50)


@pytest.mark.parametrize("name, model, base_url, expected", [
    ("groq", "openai/gpt-oss-20b", "", "api.groq.com"),
    ("gemini", "some-gemini-model", "", "generativelanguage.googleapis.com"),
    ("custom", "any-model", "https://provider.example/v1", "provider.example"),
])
def test_settings_alone_switch_the_provider(provider, monkeypatch, name, model, base_url, expected):
    monkeypatch.setattr(settings, "LLM_PROVIDER", name)
    monkeypatch.setattr(settings, "LLM_MODEL", model)
    monkeypatch.setattr(settings, "LLM_BASE_URL", base_url)
    monkeypatch.setattr(settings, "LLM_API_KEY", "test")
    assert ask().kind == "health_insurance"
    assert expected in provider.base_url
    assert provider.sent[0]["model"] == model


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test")


def test_wrong_label_is_sent_back_for_correction(provider, key):
    provider.replies = [bad_request("json_validate_failed"), '{"kind": "banana"}', GOOD]
    assert ask().kind == "health_insurance"
    assert "previous reply was rejected" in provider.sent[1]["messages"][1]["content"]


def test_model_without_schema_support_gets_the_schema_in_words(provider, key):
    provider.replies = [bad_request("unsupported"), GOOD]
    assert ask().kind == "health_insurance"
    assert provider.sent[1]["response_format"] == {"type": "json_object"}
    assert json.dumps(DocumentCheck.model_json_schema()) in provider.sent[1]["messages"][0]["content"]


def test_gives_up_with_a_clear_message(provider, key):
    provider.replies = ["not json"] * 3
    with pytest.raises(LLMError, match="incomplete"):
        ask()


def test_unknown_provider_is_explained(monkeypatch, key):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "grok")
    monkeypatch.setattr(settings, "LLM_BASE_URL", "")
    with pytest.raises(LLMError, match="Use groq, gemini"):
        ask()


def test_backup_model_is_used_at_the_limit(provider, key, monkeypatch):
    monkeypatch.setattr(settings, "LLM_MODEL", "main")
    monkeypatch.setattr(settings, "LLM_BACKUP_MODEL", "backup")
    response = httpx.Response(429, request=httpx.Request("POST", "http://test"))
    provider.replies = [openai.RateLimitError("limit", response=response, body=None), GOOD]
    assert ask().kind == "health_insurance"
    assert [r["model"] for r in provider.sent] == ["main", "backup"]


@pytest.mark.parametrize("kind", ["overloaded", "timeout"])
def test_backup_model_answers_when_the_provider_has_a_problem(provider, monkeypatch, kind):
    request = httpx.Request("POST", "http://test")
    problem = openai.APITimeoutError(request) if kind == "timeout" else openai.InternalServerError(
        "overloaded", response=httpx.Response(503, request=request), body=None
    )
    provider.replies = [problem, GOOD]
    reply = llm.visitor_llm("gemini", "key").ask(
        system="s", user="u", reply_type=DocumentCheck, max_tokens=50
    )
    assert reply.kind == "health_insurance"
    assert [r["model"] for r in provider.sent] == list(llm.VISITOR_MODELS["gemini"])
