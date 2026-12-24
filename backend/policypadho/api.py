"""HTTP API (FastAPI, comparable to Express with built-in request validation)."""

import json
import logging
import secrets
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, FastAPI, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, EmailStr, Field, HttpUrl

from . import accounts, library, limits, store
from .answers import answer_question, stream_answer
from .errors import DocumentRejected, LLMError, UserFacingError
from .ingest import ingest_pdf
from .llm import LLM, default_llm, visitor_llm
from .settings import (
    CLIENT_IP_HEADER,
    FREE_QUESTIONS_TOTAL, MAX_UPLOAD_BYTES, PRODUCTION, SESSION_DAYS,
    UPLOAD_LIFETIME_MINUTES,
)

log = logging.getLogger("policypadho")
NO_QUESTIONS_LEFT = "You have used today's free questions. Add your own free API key to continue."


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.create_tables()
    store.delete_expired_uploads()
    yield


app = FastAPI(title="PolicyPadho", lifespan=lifespan)

# ---------- errors: one place decides the status code of each kind ----------

STATUS = {
    DocumentRejected: 422, LLMError: 503, limits.LimitReached: 429, accounts.AccountError: 400,
}


@app.exception_handler(UserFacingError)
def user_facing_error(_: Request, error: UserFacingError):
    status = next((code for kind, code in STATUS.items() if isinstance(error, kind)), 400)
    return JSONResponse(status_code=status, content={"detail": str(error)})


# ---------- who is asking ----------


def current_user(cw_session: Annotated[str | None, Cookie()] = None) -> dict | None:
    return accounts.user_of_session(cw_session)


MaybeUser = Annotated[dict | None, Depends(current_user)]


def signed_in(user: MaybeUser) -> dict:
    if user is None:
        raise HTTPException(401, "Sign in first.")
    return user


def admin_only(user: Annotated[dict, Depends(signed_in)]) -> dict:
    if not user["is_admin"]:
        raise HTTPException(403, "Only an admin can do this.")
    return user


User = Annotated[dict, Depends(signed_in)]
Admin = Annotated[dict, Depends(admin_only)]


def set_cookie(response: Response, name: str, value: str, days: int) -> None:
    # httponly: page scripts cannot read it. samesite: other websites cannot use it.
    response.set_cookie(
        name, value, max_age=days * 86400, httponly=True, samesite="lax", secure=PRODUCTION
    )


def visitor_id(response: Response, cw_visitor: Annotated[str | None, Cookie()] = None) -> str:
    if cw_visitor and len(cw_visitor) == 22:
        return cw_visitor
    new = secrets.token_urlsafe(16)
    set_cookie(response, "cw_visitor", new, 30)
    return new


def client_ip(request: Request) -> str:
    address = request.headers.get(CLIENT_IP_HEADER, "") if CLIENT_IP_HEADER else ""
    return address.split(",")[0].strip() or "everybody"


Visitor = Annotated[str, Depends(visitor_id)]
Ip = Annotated[str, Depends(client_ip)]
UploadToken = Annotated[str | None, Header(alias="X-Upload-Token")]


@dataclass
class Ai:
    """Which AI to use, and whether it is paid for by the visitor's own key."""

    llm: LLM
    own_key: bool


def choose_ai(
    default: Annotated[LLM, Depends(default_llm)],
    provider: Annotated[str | None, Header(alias="X-AI-Provider")] = None,
    key: Annotated[str | None, Header(alias="X-AI-Key")] = None,
) -> Ai:
    # The visitor's key lives only in this object, for this request. It is never saved or logged.
    if provider and key:
        return Ai(llm=visitor_llm(provider, key), own_key=True)
    return Ai(llm=default, own_key=False)


CurrentAi = Annotated[Ai, Depends(choose_ai)]

# ---------- policies and questions ----------


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/info")
def info(ai: CurrentAi):
    """What the page must tell people before they upload something."""
    return {"ai_provider": ai.llm.provider, "upload_minutes": UPLOAD_LIFETIME_MINUTES}


@app.get("/policies")
def policies():
    return store.list_policies()


@app.get("/policies/{document_id}")
def policy(document_id: UUID):
    document = store.get_document(document_id)
    if document is None:
        raise HTTPException(404, "This policy was not found.")
    return {
        **document,
        "ready_questions": library.ready_questions(document_id),
        "contact": library.insurer_contact(document["insurer"]),
    }


@app.get("/policies/{document_id}/pdf")
def policy_pdf(document_id: UUID):
    data = store.policy_pdf(document_id)
    if data is None:
        raise HTTPException(404, "The PDF of this policy is not available.")
    return Response(data, media_type="application/pdf", headers={"Cache-Control": "public, max-age=3600"})


def readable_document(document_id: UUID, token: UploadToken = None) -> UUID:
    # The same reply for "does not exist", "expired" and "not yours", so ids reveal nothing.
    if store.get_document(document_id, token) is None:
        raise HTTPException(404, "This document was not found or has expired.")
    return document_id


Readable = Annotated[UUID, Depends(readable_document)]


@app.get("/questions-left")
def questions_left(visitor: Visitor, user: MaybeUser, ip: Ip):
    return {"left": limits.questions_left(visitor, user, ip)}


@app.post("/documents/{document_id}/ask")
def ask(document_id: Readable, body: Question, ai: CurrentAi, visitor: Visitor, user: MaybeUser, ip: Ip):
    if ready := library.ready_answer(document_id, body.question):
        return ready
    counters = {} if ai.own_key else limits.question_limits(visitor, user, ip)
    limits.use(counters, NO_QUESTIONS_LEFT)
    try:
        return asdict(answer_question(document_id, body.question, ai.llm))
    except Exception:
        limits.give_back(counters)  # a failed question does not count
        raise


@app.post("/documents/{document_id}/ask/stream")
def ask_stream(
    document_id: Readable, body: Question, ai: CurrentAi, visitor: Visitor, user: MaybeUser, ip: Ip,
    response: Response,
):
    """The same as /ask, but sends one JSON object per line while the answer is made."""
    ready = library.ready_answer(document_id, body.question)
    counters = {} if ready or ai.own_key else limits.question_limits(visitor, user, ip)
    limits.use(counters, NO_QUESTIONS_LEFT)

    def events():
        try:
            if ready:
                yield {"type": "answer", "answer": ready}
            else:
                yield from stream_answer(document_id, body.question, ai.llm)
        except UserFacingError as error:
            limits.give_back(counters)
            yield {"type": "error", "detail": str(error)}
        except Exception:
            log.exception("answering failed")
            limits.give_back(counters)
            yield {"type": "error", "detail": "Something went wrong on our side. Please try again."}

    return StreamingResponse(
        (json.dumps(event) + "\n" for event in events()),
        media_type="application/x-ndjson",
        # no-transform stops servers in between from collecting the lines before sending them.
        headers={"Cache-Control": "no-store, no-transform", **_cookies(response)},
    )


def _cookies(response: Response) -> dict[str, str]:
    """A returned response replaces the shared one, so carry a new visitor cookie over."""
    cookie = response.headers.get("set-cookie")
    return {"set-cookie": cookie} if cookie else {}


@app.post("/uploads", status_code=201)
def upload(file: UploadFile, ai: CurrentAi, ip: Ip):
    if not ai.own_key:
        limits.use(limits.upload_limits(ip), "Too many uploads today. Add your own API key to continue.")
    store.delete_expired_uploads()
    # Read one byte more than allowed: enough to know it is too large without loading it all.
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    document_id, token = ingest_pdf(data, title="Your policy", llm=ai.llm, private=True)
    return {"id": document_id, "token": token, "expires_in_minutes": UPLOAD_LIFETIME_MINUTES}


@app.delete("/uploads/{document_id}", status_code=204)
def delete_upload(document_id: UUID, token: UploadToken = None):
    if not token or not store.delete_upload(document_id, token):
        raise HTTPException(404, "This document was not found or has expired.")


# ---------- accounts ----------


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=200)


class SignIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=200)


@app.get("/me")
def me(user: MaybeUser):
    if user is None:
        return None
    return {
        "email": user["email"], "is_admin": user["is_admin"],
        "favourites": accounts.favourites(user["id"]),
    }


@app.post("/sign-up", status_code=201)
def sign_up(body: Credentials, response: Response, ip: Ip):
    limits.use({f"sign-up:{limits.network_key(ip)}": 10}, "Too many new accounts today. Try tomorrow.")
    user_id = accounts.sign_up(body.email, body.password)
    set_cookie(response, "cw_session", accounts.start_session(user_id), SESSION_DAYS)
    return {"ok": True}


@app.post("/sign-in")
def sign_in(body: SignIn, response: Response, ip: Ip):
    # Counts failures only: a correct password gives the attempt back.
    attempts = {
        # For each account and network together, so a stranger elsewhere cannot lock the owner out.
        f"sign-in:{limits.network_key(ip + body.email.lower())}": 10,
        f"sign-in:{limits.network_key(ip)}": 200,
    }
    limits.use(attempts, "Too many wrong passwords today. Try again tomorrow.")
    user_id = accounts.sign_in(body.email, body.password)
    limits.give_back(attempts)
    set_cookie(response, "cw_session", accounts.start_session(user_id), SESSION_DAYS)
    return {"ok": True}


@app.post("/sign-out", status_code=204)
def sign_out(response: Response, cw_session: Annotated[str | None, Cookie()] = None):
    if cw_session:
        accounts.end_session(cw_session)
    response.delete_cookie("cw_session")


@app.put("/favourites/{document_id}", status_code=204)
def add_favourite(document_id: UUID, user: User):
    accounts.set_favourite(user["id"], document_id, True)


@app.delete("/favourites/{document_id}", status_code=204)
def remove_favourite(document_id: UUID, user: User):
    accounts.set_favourite(user["id"], document_id, False)


# ---------- admin ----------


class Contact(BaseModel):
    # HttpUrl refuses "javascript:" links, which could run code when clicked.
    website: HttpUrl | None = None
    helpline: str | None = Field(None, max_length=80)
    email: EmailStr | None = None


@app.get("/admin")
def admin_overview(_: Admin):
    numbers = {**library.admin_numbers(), "questions_limit": FREE_QUESTIONS_TOTAL}
    policies = [
        {**p, "contact": library.insurer_contact(p["insurer"])} for p in store.list_policies()
    ]
    return {"numbers": numbers, "policies": policies}


@app.post("/admin/policies", status_code=201)
def admin_add_policy(
    _: Admin, ai: CurrentAi, file: UploadFile,
    insurer: Annotated[str, Form(min_length=2, max_length=80)],
    title: Annotated[str, Form(min_length=2, max_length=120)],
    source_url: Annotated[HttpUrl | None, Form()] = None,
):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    document_id, _token = ingest_pdf(
        data, title=title.strip(), insurer=insurer.strip(), llm=ai.llm,
        source_url=str(source_url) if source_url else None,
    )
    return {"id": document_id}


@app.delete("/admin/policies/{document_id}", status_code=204)
def admin_delete_policy(document_id: UUID, _: Admin):
    if not library.delete_policy(document_id):
        raise HTTPException(404, "This policy was not found.")


@app.put("/admin/insurers/{name}", status_code=204)
def admin_save_contact(name: str, body: Contact, _: Admin):
    library.save_contact(name, str(body.website) if body.website else None, body.helpline, body.email)
