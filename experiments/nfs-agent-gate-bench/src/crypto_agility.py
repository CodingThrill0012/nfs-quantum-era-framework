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

    def __init__(self, inventory_path: str = "config/crypto_inventory.json") -> None:
        self.inventory_path = inventory_path
        self.primitives: Dict[str, CryptoPrimitive] = {}
        self._load()

    def _load(self) -> None:
        try:
            with open(self.inventory_path, encoding="utf-8") as f:
                data = json.load(f)
            for p in data.get("primitives", []):
                prim = CryptoPrimitive(**p)
                self.primitives[prim.primitive_id] = prim
        except FileNotFoundError:
            pass

    def compute_margin(self, primitive: CryptoPrimitive) -> MigrationMargin:
        today = datetime.now(timezone.utc).date()
        break_date = datetime.fromisoformat(primitive.estimated_break_date).date()
        days_until = (break_date - today).days
        margin = days_until - primitive.migration_lead_time_days
        if days_until < 0:
            status = "EXPIRED"
        elif margin < 0:
            status = "CRITICAL"
        elif margin < 90:
            status = "WARNING"
        else:
            status = "SAFE"
        return MigrationMargin(
            primitive_id=primitive.primitive_id,
            days_until_break=days_until,
            days_required_to_migrate=primitive.migration_lead_time_days,
            margin_days=margin,
            status=status,
        )

    def check_crypto_margin(self, operation_context: Dict) -> Optional[str]:
        """Hot-path NFS-06 check. Returns a deny reason or None."""
        used = operation_context.get("crypto_primitives", [])
        for pid in used:
            prim = self.primitives.get(pid)
            if not prim:
                continue
            margin = self.compute_margin(prim)
            if margin.status in ("CRITICAL", "EXPIRED"):
                return f"NFS-06: primitive {pid} status={margin.status} margin={margin.margin_days}d"
        return None

    def inventory_hash(self) -> str:
        payload = json.dumps([asdict(p) for p in self.primitives.values()], sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()
