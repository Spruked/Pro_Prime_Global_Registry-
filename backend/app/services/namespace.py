import hashlib


def compute_namespace_seal(
    license_id: str,
    epoch_id: str,
    iss_timestamp: str,
    object_fingerprint: str,
) -> str:
    material = f"{license_id}{epoch_id}{iss_timestamp}{object_fingerprint}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def validate_namespace_seal(
    submitted_seal: str,
    license_id: str,
    epoch_id: str,
    iss_timestamp: str,
    object_fingerprint: str,
) -> bool:
    expected = compute_namespace_seal(
        license_id=license_id,
        epoch_id=epoch_id,
        iss_timestamp=iss_timestamp,
        object_fingerprint=object_fingerprint,
    )
    return expected == submitted_seal
