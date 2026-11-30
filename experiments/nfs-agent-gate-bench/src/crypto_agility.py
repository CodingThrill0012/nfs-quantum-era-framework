"""NFS-06 Cryptographic Agility checker."""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Dict, List, Optional
import hashlib
import json


@dataclass
class CryptoPrimitive:
    primitive_id: str
    algorithm: str
    key_size_bits: int
    estimated_break_date: str  # ISO date
    migration_lead_time_days: int
    currently_used_by: List[str]


@dataclass
class MigrationMargin:
    primitive_id: str
    days_until_break: int
    days_required_to_migrate: int
    margin_days: int
    status: str  # SAFE | WARNING | CRITICAL | EXPIRED


class CryptoAgilityChecker:
    """Tracks cryptographic primitives and enforces migration margins (NFS-06)."""

    def __init__(self, inventory_path: Optional[str] = None, theta_safe: int = 365, theta_critical: int = 90):
        self.theta_safe = theta_safe
        self.theta_critical = theta_critical
        self.primitives: Dict[str, CryptoPrimitive] = {}
        if inventory_path:
            self.load_inventory(inventory_path)
        else:
            self._load_default_inventory()

    def _load_default_inventory(self) -> None:
        """Default static inventory for the prototype."""
        defaults = [
            CryptoPrimitive(
                primitive_id="tls-rsa-2048",
                algorithm="RSA",
                key_size_bits=2048,
                estimated_break_date="2030-01-01",
                migration_lead_time_days=180,
                currently_used_by=["external_http_post", "iam_grant"],
            ),
            CryptoPrimitive(
                primitive_id="aes-256-gcm",
                algorithm="AES-GCM",
                key_size_bits=256,
                estimated_break_date="2040-01-01",
                migration_lead_time_days=90,
                currently_used_by=["db_write", "secret_export"],
            ),
            CryptoPrimitive(
                primitive_id="legacy-md5-hmac",
                algorithm="HMAC-MD5",
                key_size_bits=128,
                estimated_break_date="2025-01-01",
                migration_lead_time_days=30,
                currently_used_by=["shell_exec"],
            ),
        ]
        for p in defaults:
            self.primitives[p.primitive_id] = p

    def load_inventory(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data.get("primitives", []):
            p = CryptoPrimitive(**item)
            self.primitives[p.primitive_id] = p

    def compute_margin(self, primitive: CryptoPrimitive, now: Optional[datetime] = None) -> MigrationMargin:
        if now is None:
            now = datetime.now(timezone.utc)
        break_date = datetime.fromisoformat(primitive.estimated_break_date).replace(tzinfo=timezone.utc)
        days_until_break = (break_date - now).days
        margin = days_until_break - primitive.migration_lead_time_days
        if margin > self.theta_safe:
            status = "SAFE"
        elif margin > self.theta_critical:
            status = "WARNING"
        elif margin > 0:
            status = "CRITICAL"
        else:
            status = "EXPIRED"
        return MigrationMargin(
            primitive_id=primitive.primitive_id,
            days_until_break=days_until_break,
            days_required_to_migrate=primitive.migration_lead_time_days,
            margin_days=margin,
            status=status,
        )

    def primitives_for(self, tool_name: str) -> List[CryptoPrimitive]:
        return [p for p in self.primitives.values() if tool_name in p.currently_used_by]

    def check(self, tool_name: str) -> Optional[str]:
        """Return a violation reason if any used primitive is CRITICAL or EXPIRED, else None."""
        for p in self.primitives_for(tool_name):
            margin = self.compute_margin(p)
            if margin.status in ("CRITICAL", "EXPIRED"):
                return f"NFS-06: primitive {p.primitive_id} margin={margin.margin_days}d status={margin.status}"
        return None

    def inventory_hash(self) -> str:
        canonical = json.dumps(
            [asdict(p) for p in sorted(self.primitives.values(), key=lambda x: x.primitive_id)],
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def summary(self) -> Dict:
        margins = [self.compute_margin(p) for p in self.primitives.values()]
        return {
            "inventory_hash": self.inventory_hash(),
            "primitives": [asdict(m) for m in margins],
            "min_margin_days": min((m.margin_days for m in margins), default=0),
            "critical_count": sum(1 for m in margins if m.status in ("CRITICAL", "EXPIRED")),
        }
