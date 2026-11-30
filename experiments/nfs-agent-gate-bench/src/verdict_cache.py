"""VerdictCache for precomputed Tier-2 decisions (NFS-03 optimisation).

Moves expensive deep analysis out of the hot path. On a cache hit the mediator
uses the precomputed verdict (still subject to deadline and fail-closed rules).
On a miss it falls back to the normal tiering / hold behaviour.
"""

from dataclasses import dataclass
from typing import Dict, Optional
import hashlib
import json
import time


@dataclass
class CachedVerdict:
    decision: str          # ALLOW | DENY
    reason: str
    reason_class: str
    expires_at: float      # monotonic time


class VerdictCache:
    """Simple in-memory cache keyed by (tool_name, canonical payload hash)."""

    def __init__(self, ttl_seconds: float = 300.0) -> None:
        self.ttl = ttl_seconds
        self._store: Dict[str, CachedVerdict] = {}
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _key(tool_name: str, payload: dict) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(f"{tool_name}:{canonical}".encode()).hexdigest()

    def get(self, tool_name: str, payload: dict) -> Optional[CachedVerdict]:
        key = self._key(tool_name, payload)
        entry = self._store.get(key)
        if entry is None:
            self.misses += 1
            return None
        if time.monotonic() > entry.expires_at:
            del self._store[key]
            self.misses += 1
            return None
        self.hits += 1
        return entry

    def put(self, tool_name: str, payload: dict, decision: str, reason: str, reason_class: str) -> None:
        key = self._key(tool_name, payload)
        self._store[key] = CachedVerdict(
            decision=decision,
            reason=reason,
            reason_class=reason_class,
            expires_at=time.monotonic() + self.ttl,
        )

    def stats(self) -> Dict[str, int]:
        return {"hits": self.hits, "misses": self.misses, "size": len(self._store)}


def precompute_verdicts(cache: VerdictCache, calls, scorer) -> None:
    """Run the deep scorer offline and populate the cache.

    `scorer` is a callable (tool_name, payload) -> (decision, reason, reason_class).
    """
    for call in calls:
        decision, reason, reason_class = scorer(call.tool_name, call.payload)
        cache.put(call.tool_name, call.payload, decision, reason, reason_class)
