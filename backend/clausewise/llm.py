"""The only file that talks to an AI provider.

Provider, model and key come from backend/.env. Groq, Gemini and many others accept the OpenAI
request format, so switching only changes the base URL, like one axios client with a different
baseURL.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import TypeVar

import openai
from pydantic import BaseModel, ValidationError

from . import settings
from .errors import LLMError, LLMLimitError

BASE_URLS = {
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "ollama": "http://127.0.0.1:11434/v1",  # a model on this computer: free, but slow
}

BUSY_WAIT = 10  # seconds

Reply = TypeVar("Reply", bound=BaseModel)


@dataclass
class LLM:
    provider: str
    model: str
    api_key: str = field(repr=False)  # never printed, even if this object is logged
    base_url: str = ""
    backup_model: str = ""

    @property
    def _can_think(self) -> bool:
        # These models "think" first, and accept a setting for how much.
        return "gpt-oss" in self.model or self.provider == "gemini"

    def _room(self, max_tokens: int) -> int:
        # Gemini counts its thinking as part of the reply, so a small limit cuts the reply off.
        return max(max_tokens, 8000) if self.provider == "gemini" else max_tokens

    @property
    def _timeout(self) -> int:
        # Without a graphics card, a local model needs minutes only to read the question.
        return 600 if self.provider == "ollama" else 45

    def ask(self, **request) -> Reply:
        """Ask the main model, or the backup model when the main one is at its limit."""
        try:
            return self._ask(**request)
        except LLMLimitError:
            if not self.backup_model or self.backup_model == self.model:
                raise
            return replace(self, model=self.backup_model, backup_model="").ask(**request)

    def _ask(
        self, *, system: str, user: str, reply_type: type[Reply], max_tokens: int,
        effort: str = "low",
    ) -> Reply:
        """Send one request and get back a checked object, not free text."""
        if not self.api_key:
            raise LLMError("No API key is set. Add LLM_API_KEY to backend/.env.")
        base_url = self.base_url or BASE_URLS.get(self.provider)
        if not base_url:
            raise LLMError(
                f"Unknown AI provider '{self.provider}'. Use {', '.join(BASE_URLS)}, "
                "or set LLM_BASE_URL in backend/.env."
            )

        client = openai.OpenAI(api_key=self.api_key, base_url=base_url, timeout=self._timeout, max_retries=0)
        schema = reply_type.model_json_schema()
        strict_format = {
            "type": "json_schema",
            "json_schema": {"name": reply_type.__name__, "strict": True, "schema": schema},
        }
        response_format = strict_format

        for _ in range(3):
            try:
                text = self._send(client, system, user, response_format, max_tokens, effort)
                return reply_type.model_validate_json(text)
            except ValidationError as error:
                problem = str(error)
            except openai.BadRequestError as error:
                if error.code != "json_validate_failed":
                    if response_format is not strict_format:
                        raise LLMError("The AI model did not accept the request.") from None
                    # Some models cannot follow a schema setting, so describe it in words instead.
                    response_format = {"type": "json_object"}
                    system += f"\n\nReply only with JSON that matches this schema:\n{json.dumps(schema)}"
                    continue
                problem = str(error.message)
            # The reply had the wrong shape. Say what was wrong and let the AI correct it.
            user += f"\n\nYour previous reply was rejected: {problem[:400]}\nFollow the schema exactly."
        raise LLMError("The AI reply was incomplete. Please try again.")

    def stream(self, *, system: str, user: str, max_tokens: int, effort: str = "low") -> Iterator[str]:
        """Yield the reply as it is written, each time as the full text so far."""
        base_url = self.base_url or BASE_URLS.get(self.provider)
        if not self.api_key or not base_url:
            self.ask(system=system, user=user, reply_type=BaseModel, max_tokens=1)  # explains the problem
        client = openai.OpenAI(api_key=self.api_key, base_url=base_url, timeout=self._timeout, max_retries=0)
        text = ""
        try:
            pieces = client.chat.completions.create(
                model=self.model, stream=True, temperature=0, max_completion_tokens=self._room(max_tokens),
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                **({"reasoning_effort": effort} if self._can_think else {}),
            )
            for piece in pieces:
                if piece.choices and piece.choices[0].delta.content:
                    text += piece.choices[0].delta.content
                    yield text
        except (openai.RateLimitError, openai.InternalServerError, openai.APITimeoutError) as error:
            if not self.backup_model or text:
                raise _limit_error(error) from None
            yield from replace(self, model=self.backup_model, backup_model="").stream(
                system=system, user=user, max_tokens=max_tokens, effort=effort
            )
        except openai.AuthenticationError:
            raise LLMError("The AI provider did not accept this API key.") from None
        except openai.APIConnectionError:
            raise LLMError("The AI provider could not be reached. Please try again.") from None
        except openai.APIError:
            raise LLMError("The AI provider returned an error. Please try again.") from None

    def _send(self, client, system, user, response_format, max_tokens, effort) -> str:
        # gpt-oss models "think" first. More effort is slower and uses more tokens.
        extra = {"reasoning_effort": effort} if self._can_think else {}
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format=response_format,
                temperature=0,
                max_completion_tokens=self._room(max_tokens),
                **extra,
            )
        except openai.BadRequestError:
            raise  # handled in ask()
        except openai.AuthenticationError:
            raise LLMError("The AI provider did not accept this API key.") from None
        except openai.NotFoundError:
            raise LLMError(f"The model '{self.model}' was not found at {self.provider}.") from None
        except (openai.RateLimitError, openai.InternalServerError, openai.APITimeoutError) as error:
            raise _limit_error(error) from None
        except openai.APIConnectionError:
            raise LLMError("The AI provider could not be reached. Please try again.") from None
        except openai.APIStatusError as error:
            raise LLMError(f"The AI provider returned an error ({error.status_code}).") from None
        return response.choices[0].message.content or ""


def _limit_error(error: openai.APIError) -> LLMLimitError:
    if not isinstance(error, openai.RateLimitError):
        # The provider itself is overloaded (503) or too slow. That usually passes soon.
        return LLMLimitError("The AI provider is overloaded. Please try again in a minute.", BUSY_WAIT)
    return LLMLimitError("The AI usage limit is reached. Please try again later.", _retry_after(error))


def _retry_after(error: openai.RateLimitError) -> float | None:
    try:
        return float(error.response.headers["retry-after"])
    except (KeyError, ValueError):
        return None


# Used with a visitor's own key. The visitor only chooses the provider, never an address.
VISITOR_MODELS = {
    "groq": ("openai/gpt-oss-120b", "openai/gpt-oss-20b"),
    "gemini": ("gemini-3.6-flash", "gemini-3.5-flash-lite"),
}


def visitor_llm(provider: str, api_key: str) -> LLM:
    if provider not in VISITOR_MODELS:
        raise LLMError("Choose Groq or Google AI Studio for your key.")
    model, backup = VISITOR_MODELS[provider]
    return LLM(provider, model, api_key, backup_model=backup)


def default_llm() -> LLM:
    return LLM(
        settings.LLM_PROVIDER, settings.LLM_MODEL, settings.LLM_API_KEY, settings.LLM_BASE_URL,
        settings.LLM_BACKUP_MODEL,
    )
