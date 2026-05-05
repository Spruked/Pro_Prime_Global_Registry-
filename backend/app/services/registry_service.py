import json
from datetime import datetime, timezone
from uuid import uuid4

from app.core.database import get_database
from app.models.object import (
    ObjectState,
    ProPrimeObject,
    transition_state,
)
from app.services.hash_engine import (
    compute_certificate_hash,
    compute_composite_hash,
    compute_metadata_hash,
    compute_vault_hash,
)
from app.services.namespace import validate_namespace_seal


def _as_datetime(value: str | datetime) -> datetime:
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _metadata_to_str(metadata_payload: object) -> str:
    if isinstance(metadata_payload, str):
        return metadata_payload
    return json.dumps(metadata_payload, sort_keys=True, separators=(",", ":"))


def write_object(payload: dict) -> ProPrimeObject:
    db = get_database()

    object_id = str(uuid4())
    iss_timestamp = datetime.now(timezone.utc)
    issued_timestamp = _as_datetime(payload["issued_timestamp"])
    certificate_hash = compute_certificate_hash(str(payload["certificate_payload"]))
    metadata_hash = compute_metadata_hash(_metadata_to_str(payload["metadata_payload"]))
    vault_hash = compute_vault_hash(str(payload["vault_payload"]))
    composite_hash = compute_composite_hash(
        certificate_hash,
        metadata_hash,
        vault_hash,
        str(payload["operator_id"]),
        str(payload["license_id"]),
        issued_timestamp,
    )

    namespace_ok = validate_namespace_seal(
        submitted_seal=str(payload["namespace_seal"]),
        license_id=str(payload["license_id"]),
        epoch_id=str(payload["epoch_id"]),
        iss_timestamp=iss_timestamp.isoformat(),
        object_fingerprint=composite_hash,
    )
    if not namespace_ok:
        raise ValueError("invalid_namespace_seal")

    pending_object = ProPrimeObject(
        object_id=object_id,
        operator_id=str(payload["operator_id"]),
        license_id=str(payload["license_id"]),
        nft_type=payload["nft_type"],
        certificate_hash=certificate_hash,
        metadata_hash=metadata_hash,
        vault_hash=vault_hash,
        composite_hash=composite_hash,
        tx_hash=payload.get("tx_hash"),
        chain=payload.get("chain"),
        block_number=payload.get("block_number"),
        issued_timestamp=issued_timestamp,
        iss_timestamp=iss_timestamp,
        signature=str(payload["signature"]),
        namespace_seal=str(payload["namespace_seal"]),
        object_state=ObjectState.PENDING_VERIFICATION,
    )

    db.append_object_written(pending_object)
    verified_object = transition_state(
        pending_object.model_copy(deep=True),
        ObjectState.VERIFIED,
    )
    db.append_object_state_transition(
        object_id=verified_object.object_id,
        new_state=verified_object.object_state,
    )
    return verified_object


def get_object(object_id: str) -> ProPrimeObject:
    db = get_database()
    obj = db.get_object(object_id)
    if obj is None:
        raise ValueError("object_not_found")
    return obj


def verify_object(object_id: str) -> dict:
    obj = get_object(object_id)
    return {
        "object_id": obj.object_id,
        "composite_hash": obj.composite_hash,
        "object_state": obj.object_state,
        "anchor_state": obj.anchor_state,
        "iss_timestamp": obj.iss_timestamp,
        "operator_id": obj.operator_id,
        "license_id": obj.license_id,
    }
