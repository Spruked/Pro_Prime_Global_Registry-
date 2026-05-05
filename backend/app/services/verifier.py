from dataclasses import dataclass
from typing import Any

from app.services.hash_engine import (
    compute_certificate_hash,
    compute_composite_hash,
    compute_metadata_hash,
    compute_vault_hash,
)


@dataclass(slots=True)
class VerificationResult:
    match: bool
    discrepancies: list[dict[str, Any]]


def verify_batch(
    submitted_hashes: dict,
    decrypted_payload: dict,
    operator_id: str,
    license_id: str,
) -> VerificationResult:
    discrepancies: list[dict[str, Any]] = []
    objects = decrypted_payload.get("objects")
    if not isinstance(objects, list):
        return VerificationResult(
            match=False,
            discrepancies=[
                {
                    "field": "objects",
                    "reason": "missing_or_invalid_objects_array",
                }
            ],
        )

    for index, obj in enumerate(objects):
        if not isinstance(obj, dict):
            discrepancies.append(
                {
                    "object_index": index,
                    "field": "object",
                    "reason": "invalid_object_entry",
                }
            )
            continue

        certificate_data = str(obj.get("certificate_payload", ""))
        metadata_value = obj.get("metadata_payload", {})
        vault_data = str(obj.get("vault_payload", ""))
        issued_timestamp = str(obj.get("issued_timestamp", ""))
        object_id = str(obj.get("object_id", f"object_{index}"))
        submitted = submitted_hashes.get(object_id, {})

        metadata_data = (
            metadata_value
            if isinstance(metadata_value, str)
            else str(metadata_value)
        )
        computed_certificate_hash = compute_certificate_hash(certificate_data)
        computed_metadata_hash = compute_metadata_hash(metadata_data)
        computed_vault_hash = compute_vault_hash(vault_data)
        computed_composite_hash = compute_composite_hash(
            computed_certificate_hash,
            computed_metadata_hash,
            computed_vault_hash,
            operator_id,
            license_id,
            issued_timestamp,
        )

        expected_pairs = {
            "certificate_hash": computed_certificate_hash,
            "metadata_hash": computed_metadata_hash,
            "vault_hash": computed_vault_hash,
            "composite_hash": computed_composite_hash,
        }
        for field, expected in expected_pairs.items():
            submitted_value = submitted.get(field)
            if submitted_value != expected:
                discrepancies.append(
                    {
                        "object_id": object_id,
                        "field": field,
                        "submitted": submitted_value,
                        "computed": expected,
                    }
                )

    return VerificationResult(match=not discrepancies, discrepancies=discrepancies)
