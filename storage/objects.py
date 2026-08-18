"""Canonical term encoding and content hashes.

Hashes identify immutable term objects. They are host bookkeeping,
not cognitive symbols.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache

from core.term import Term, from_obj, to_obj


def dump_term(term: Term) -> str:
    return json.dumps(to_obj(term), separators=(",", ":"), sort_keys=True)


def load_term(text: str) -> Term:
    return from_obj(json.loads(text))


@lru_cache(maxsize=65536)
def content_hash(term: Term) -> str:
    payload = dump_term(term).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
