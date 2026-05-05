import base64
import binascii
import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, Header, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.database import AppendOnlyDatabase, get_database
from app.core.security import SecurityService, get_security_service
from app.models.batch import (
    BatchRecord,
    BatchReportResponse,
    BatchStatus,
    BatchStatusResponse,
    BatchUploadRequest,
    BatchUploadResponse,
)
from app.services.auth_service import AuthService
from app.services.hash_engine import (
    compute_certificate_hash,
    compute_composite_hash,
    compute_manifest_hash,
    compute_metadata_hash,
    compute_vault_hash,
)
from app.services.namespace import validate_namespace_seal
from app.services.verifier import verify_batch
from app.services.vault import VaultService


router = APIRouter(tags=["batch"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _decode_registry_key(raw_key: str) -> bytes:
    try:
        decoded = base64.b64decode(raw_key, validate=True)
        if len(decoded) == VaultService.KEY_SIZE:
            return decoded
    except binascii.Error:
        pass
    fallback = raw_key.encode("utf-8")
    if len(fallback) == VaultService.KEY_SIZE:
        return fallback
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="invalid_registry_vault_key",
    )


def _extract_token(
    payload: BatchUploadRequest | None,
    x_session_token: str | None,
    authorization: str | None,
) -> str:
    header_token = x_session_token
    if header_token is None and authorization and authorization.startswith("Bearer "):
        header_token = authorization.split(" ", 1)[1].strip()
    body_token = payload.session_token if payload else None

    if header_token and body_token and header_token != body_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="invalid_token",
        )
    token = header_token or body_token
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="session_token_required",
        )
    return token


def _decrypt_payload(encrypted_payload: str, settings: Settings) -> dict[str, Any]:
    envelope: dict[str, Any]
    try:
        envelope = json.loads(encrypted_payload)
    except json.JSONDecodeError:
        try:
            decoded = base64.b64decode(encrypted_payload.encode("utf-8"))
            envelope = json.loads(decoded.decode("utf-8"))
        except (binascii.Error, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="invalid_encrypted_payload",
            ) from exc

    nonce_b64 = envelope.get("nonce")
    ciphertext_b64 = envelope.get("ciphertext")
    if not isinstance(nonce_b64, str) or not isinstance(ciphertext_b64, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid_encrypted_payload",
        )
    associated_data = envelope.get("associated_data")
    try:
        nonce = VaultService.from_b64(nonce_b64)
        ciphertext = VaultService.from_b64(ciphertext_b64)
        associated_data_bytes = (
            associated_data.encode("utf-8")
            if isinstance(associated_data, str)
            else None
        )
        plaintext = VaultService.decrypt(
            nonce=nonce,
            ciphertext=ciphertext,
            key=_decode_registry_key(settings.registry_vault_key),
            associated_data=associated_data_bytes,
        )
        payload = json.loads(plaintext.decode("utf-8"))
    except (ValueError, binascii.Error, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid_encrypted_payload",
        ) from exc

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid_decrypted_payload",
        )
    return payload


def _to_string(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, sort_keys=True)


@router.post("/upload", response_model=BatchUploadResponse)
def upload_batch(
    payload: BatchUploadRequest | None = Body(default=None),
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: AppendOnlyDatabase = Depends(get_database),
    security: SecurityService = Depends(get_security_service),
    settings: Settings = Depends(get_settings),
) -> BatchUploadResponse:
    token = _extract_token(payload, x_session_token, authorization)
    auth_service = AuthService(db=db, security=security)
    try:
        token_claims = auth_service.verify_session_token(token)
    except HTTPException as exc:
        if exc.detail == "token_revoked":
            raise
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="invalid_token",
        ) from exc

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="missing_payload",
        )

    decrypted_payload = _decrypt_payload(payload.encrypted_payload, settings)
    submitted_hashes = decrypted_payload.get("submitted_hashes", {})
    if not isinstance(submitted_hashes, dict):
        submitted_hashes = {}

    verification = verify_batch(
        submitted_hashes=submitted_hashes,
        decrypted_payload=decrypted_payload,
        operator_id=token_claims["operator_id"],
        license_id=token_claims["license_id"],
    )
    discrepancy_log = list(verification.discrepancies)

    computed_manifest_hash = compute_manifest_hash(decrypted_payload)
    if payload.batch_manifest_hash != computed_manifest_hash:
        discrepancy_log.append(
            {
                "field": "batch_manifest_hash",
                "submitted": payload.batch_manifest_hash,
                "computed": computed_manifest_hash,
            }
        )

    namespace_violations: list[dict[str, Any]] = []
    objects = decrypted_payload.get("objects")
    object_ids: list[str] = []
    if isinstance(objects, list):
        for index, obj in enumerate(objects):
            if not isinstance(obj, dict):
                continue
            object_id = str(obj.get("object_id", f"object_{index}"))
            object_ids.append(object_id)
            issued_timestamp = str(obj.get("issued_timestamp", ""))
            iss_timestamp = str(obj.get("iss_timestamp", ""))
            certificate_hash = compute_certificate_hash(
                _to_string(obj.get("certificate_payload", ""))
            )
            metadata_hash = compute_metadata_hash(
                _to_string(obj.get("metadata_payload", {}))
            )
            vault_hash = compute_vault_hash(_to_string(obj.get("vault_payload", "")))
            object_fingerprint = compute_composite_hash(
                certificate_hash,
                metadata_hash,
                vault_hash,
                token_claims["operator_id"],
                token_claims["license_id"],
                issued_timestamp,
            )
            submitted_seal = str(obj.get("namespace_seal", ""))
            if not validate_namespace_seal(
                submitted_seal=submitted_seal,
                license_id=token_claims["license_id"],
                epoch_id=token_claims["epoch_id"],
                iss_timestamp=iss_timestamp,
                object_fingerprint=object_fingerprint,
            ):
                namespace_violations.append(
                    {
                        "object_id": object_id,
                        "field": "namespace_seal",
                        "reason": "contamination_attempt",
                    }
                )

    if namespace_violations:
        final_status = BatchStatus.REJECTED
        discrepancy_log.extend(namespace_violations)
    elif discrepancy_log:
        final_status = BatchStatus.QUARANTINED
    else:
        final_status = BatchStatus.VERIFIED

    now = utc_now()
    batch_id = str(uuid4())
    record = BatchRecord(
        batch_id=batch_id,
        operator_id=token_claims["operator_id"],
        license_id=token_claims["license_id"],
        epoch_id=token_claims["epoch_id"],
        session_token=token,
        batch_manifest_hash=payload.batch_manifest_hash,
        status=BatchStatus.PENDING,
        submitted_at=now,
        verified_at=None,
        discrepancy_log=None,
        object_ids=object_ids or None,
    )
    db.append_batch_submitted(record)
    db.append_batch_evaluated(
        batch_id=batch_id,
        status=final_status,
        verified_at=now,
        discrepancy_log=discrepancy_log or None,
    )
    batch_count = db.get_operator_batch_count(
        operator_id=token_claims["operator_id"],
        window_hours=settings.batch_anomaly_window_hours,
    )
    if batch_count > settings.batch_anomaly_threshold:
        db.flag_anomaly(
            operator_id=token_claims["operator_id"],
            reason=(
                f"High batch volume: {batch_count} in "
                f"{settings.batch_anomaly_window_hours}h"
            ),
        )

    return BatchUploadResponse(
        batch_id=batch_id,
        status=final_status,
        discrepancy_log=discrepancy_log or None,
    )


@router.get("/{batch_id}/status", response_model=BatchStatusResponse)
def get_batch_status(
    batch_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
) -> BatchStatusResponse:
    record = db.get_batch(batch_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="batch_not_found",
        )
    return BatchStatusResponse(
        batch_id=record.batch_id,
        status=record.status,
        submitted_at=record.submitted_at,
        verified_at=record.verified_at,
    )


@router.get("/{batch_id}/report", response_model=BatchReportResponse)
def get_batch_report(
    batch_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
) -> BatchReportResponse:
    record = db.get_batch(batch_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="batch_not_found",
        )
    return BatchReportResponse(
        batch_id=record.batch_id,
        status=record.status,
        discrepancy_log=record.discrepancy_log,
    )
