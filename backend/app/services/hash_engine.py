import hashlib
import json
from datetime import datetime
from typing import Any


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def compute_certificate_hash(data: str) -> str:
    return _sha256(data)


def compute_metadata_hash(data: str) -> str:
    return _sha256(data)


def compute_vault_hash(data: str) -> str:
    return _sha256(data)


def compute_composite_hash(
    certificate_hash: str,
    metadata_hash: str,
    vault_hash: str,
    operator_id: str,
    license_id: str,
    issued_timestamp: str | datetime,
) -> str:
    if isinstance(issued_timestamp, datetime):
        issued_value = issued_timestamp.isoformat()
    else:
        issued_value = issued_timestamp
    material = (
        f"{certificate_hash}"
        f"{metadata_hash}"
        f"{vault_hash}"
        f"{operator_id}"
        f"{license_id}"
        f"{issued_value}"
    )
    return _sha256(material)


def compute_manifest_hash(payload: dict[str, Any]) -> str:
    return _sha256(_canonical(payload))
