import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

from app.models.dispute import DecisionBasis, DisputeRecord, ResolutionType
from app.models.object import ProPrimeObject


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def earlier_by_iss_timestamp(
    object_a: ProPrimeObject,
    object_b: ProPrimeObject,
) -> ProPrimeObject:
    return object_a if object_a.iss_timestamp <= object_b.iss_timestamp else object_b


def earlier_by_block_number(
    object_a: ProPrimeObject,
    object_b: ProPrimeObject,
) -> ProPrimeObject:
    a_block = object_a.block_number if object_a.block_number is not None else 2**63 - 1
    b_block = object_b.block_number if object_b.block_number is not None else 2**63 - 1
    if a_block == b_block:
        return earlier_by_iss_timestamp(object_a, object_b)
    return object_a if a_block < b_block else object_b


def the_other(
    object_a: ProPrimeObject,
    object_b: ProPrimeObject,
    winner: ProPrimeObject,
) -> ProPrimeObject:
    return object_b if winner is object_a else object_a


def resolve_dispute(object_a: ProPrimeObject, object_b: ProPrimeObject) -> DisputeRecord:
    if object_a.object_id != object_b.object_id:
        raise ValueError("Not a dispute — these are separate objects")

    input_hash = _sha256(
        json.dumps(object_a.model_dump(mode="json"), sort_keys=True, default=str)
        + json.dumps(object_b.model_dump(mode="json"), sort_keys=True, default=str)
    )

    if object_a.composite_hash == object_b.composite_hash:
        if object_a.operator_id != object_b.operator_id:
            resolution_type = ResolutionType.REPLAY
            winner = earlier_by_iss_timestamp(object_a, object_b)
            loser = the_other(object_a, object_b, winner)
            basis = DecisionBasis.ISS_TIMESTAMP
        else:
            resolution_type = ResolutionType.DUPLICATE_MINT
            winner = earlier_by_iss_timestamp(object_a, object_b)
            loser = the_other(object_a, object_b, winner)
            basis = DecisionBasis.ISS_TIMESTAMP
    else:
        if object_a.vault_hash == object_b.vault_hash:
            resolution_type = ResolutionType.METADATA_DRIFT
            winner = earlier_by_block_number(object_a, object_b)
            loser = the_other(object_a, object_b, winner)
            basis = DecisionBasis.BLOCK_NUMBER
        else:
            resolution_type = ResolutionType.TRUE_FORK
            winner = earlier_by_block_number(object_a, object_b)
            loser = the_other(object_a, object_b, winner)
            basis = DecisionBasis.BLOCK_NUMBER

    if (
        object_a.composite_hash == object_b.composite_hash
        and object_a.vault_hash == object_b.vault_hash
        and object_a.iss_timestamp == object_b.iss_timestamp
    ):
        resolution_type = ResolutionType.CORRUPTION
        winner = None
        loser = None
        basis = DecisionBasis.ESCALATED

    if winner and loser and winner.object_id == loser.object_id:
        loser = None

    dispute_id = str(uuid4())
    created_at = datetime.now(timezone.utc)
    winner_id = winner.object_id if winner else "NONE"
    audit_hash = _sha256(
        dispute_id
        + object_a.object_id
        + object_b.object_id
        + resolution_type.value
        + str(winner_id)
        + basis.value
        + str(created_at)
    )

    return DisputeRecord(
        dispute_id=dispute_id,
        object_id=object_a.object_id,
        object_a_ref=object_a.object_id,
        object_b_ref=object_b.object_id,
        resolution_type=resolution_type,
        winner_object_id=winner.object_id if winner else None,
        loser_object_id=loser.object_id if loser else None,
        decision_basis=basis,
        input_hash=input_hash,
        audit_hash=audit_hash,
        created_at=created_at,
        escalated=(resolution_type == ResolutionType.CORRUPTION),
        escalation_note=(
            "CORRUPTION detected — both objects frozen, manual review required"
            if resolution_type == ResolutionType.CORRUPTION
            else None
        ),
    )
