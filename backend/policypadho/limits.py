"""Counts how often something is used today, so nobody can use up the shared AI quota."""

import hashlib

from .errors import UserFacingError
from .settings import (
    FREE_QUESTIONS_NETWORK, FREE_QUESTIONS_TOTAL, FREE_QUESTIONS_USER, FREE_QUESTIONS_VISITOR,
    FREE_UPLOADS_NETWORK,
)
from .store import connect


class LimitReached(UserFacingError):
    pass


def network_key(ip: str) -> str:
    # A hash, so no list of visitors' addresses is kept.
    return hashlib.sha256(f"policypadho:{ip}".encode()).hexdigest()[:24]


def use(limits: dict[str, int], message: str) -> None:
    """Add one to every counter, or to none of them if any is already at its limit."""
    with connect() as conn:  # an exception undoes everything in this transaction
        for key, limit in sorted(limits.items()):  # always the same order, so no deadlock
            row = conn.execute(
                """INSERT INTO usage (key, count) VALUES (%s, 1)
                   ON CONFLICT (day, key) DO UPDATE SET count = usage.count + 1
                   WHERE usage.count < %s RETURNING count""",
                (key, limit),
            ).fetchone()
            if row is None:
                raise LimitReached(message)


def give_back(keys) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE usage SET count = greatest(count - 1, 0) WHERE day = current_date AND key = ANY(%s)",
            (list(keys),),
        )


def used_today(key: str) -> int:
    with connect() as conn:
        row = conn.execute(
            "SELECT count FROM usage WHERE day = current_date AND key = %s", (key,)
        ).fetchone()
    return row["count"] if row else 0


def question_limits(visitor: str, user: dict | None, ip: str) -> dict[str, int]:
    person = {f"user:{user['id']}": FREE_QUESTIONS_USER} if user else {
        f"visitor:{visitor}": FREE_QUESTIONS_VISITOR
    }
    return {
        **person, f"network:{network_key(ip)}": FREE_QUESTIONS_NETWORK, "total": FREE_QUESTIONS_TOTAL
    }


def upload_limits(ip: str) -> dict[str, int]:
    return {f"upload:{network_key(ip)}": FREE_UPLOADS_NETWORK}


def questions_left(visitor: str, user: dict | None, ip: str) -> int:
    return max(0, min(n - used_today(k) for k, n in question_limits(visitor, user, ip).items()))
