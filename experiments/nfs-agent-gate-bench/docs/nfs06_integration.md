# NFS-06 Cryptographic Agility — Integration Notes

## Files Added
- `src/crypto_agility.py` — `CryptoAgilityChecker` class
- `config/crypto_inventory.json` — static inventory (includes one intentionally EXPIRED primitive)

## How to Wire into the Mediator
In `src/mediator.py`, inside `NFSRuntimeMediator.__init__`:

```python
from src.crypto_agility import CryptoAgilityChecker
self.crypto = CryptoAgilityChecker()
```

In `evaluate()`, after the Tier-0 deterministic check and before Tier-1:

```python
crypto_violation = self.crypto.check(tool_name)
if crypto_violation is not None:
    elapsed = (time.perf_counter() - start) * 1000.0
    return DecisionTrace(
        ...,
        decision="DENY",
        reason=crypto_violation,
        ...
    )
```

## Evidence Extension
In `src/evidence_nfs07.py`, after building the summary dict:

```python
summary["crypto_agility"] = tool_stub.crypto.summary()  # if the stub holds the checker
# or pass the checker explicitly
```

## Verification
The default inventory marks `legacy-md5-hmac` as already past its break date. Any call to `shell_exec` should be denied with an NFS-06 reason when the checker is active.

## Thresholds
- `theta_safe = 365` days
- `theta_critical = 90` days

These can be overridden in the `CryptoAgilityChecker` constructor by the Risk Owner.
