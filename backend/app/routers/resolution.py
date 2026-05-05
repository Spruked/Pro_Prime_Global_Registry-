from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.core.database import AppendOnlyDatabase, get_database
from app.core.rate_limit import limiter
from app.models.object import ObjectState
from app.services.registry_service import get_object as get_registry_object


router = APIRouter(tags=["resolution"])
health_router = APIRouter(tags=["health"])

settings = get_settings()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.get("/batch/{batch_id}")
@limiter.limit(settings.public_rate_limit)
async def resolve_batch(
    request: Request,
    batch_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
) -> dict:
    record = db.get_batch(batch_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="batch_not_found",
        )
    return {
        "batch_id": record.batch_id,
        "status": record.status,
        "object_ids": record.object_ids or [],
        "submitted_at": record.submitted_at,
        "verified_at": record.verified_at,
    }


@router.get("/operator/{operator_id}")
@limiter.limit(settings.public_rate_limit)
async def resolve_operator(
    request: Request,
    operator_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
) -> dict:
    operator = db.get_operator_view(operator_id)
    if operator is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="operator_not_found",
        )
    anomalies = [
        entry
        for entry in db.get_anomaly_log()
        if entry.get("operator_id") == operator_id
    ]
    batches = db.list_batches_by_operator(operator_id)
    return {
        "operator_id": operator.operator_id,
        "license_id": operator.license_id,
        "status": operator.status,
        "created_at": operator.created_at,
        "batch_count_24h": db.get_operator_batch_count(operator_id, window_hours=24),
        "anomaly_count": len(anomalies),
        "batches": batches,
    }


@router.get("/audit")
@limiter.limit(settings.audit_rate_limit)
async def resolve_audit_log(
    request: Request,
    db: AppendOnlyDatabase = Depends(get_database),
) -> list:
    return db.list_disputes()


@router.get("/{object_id}")
@limiter.limit(settings.public_rate_limit)
async def resolve_object(
    request: Request,
    object_id: str,
) -> dict:
    try:
        obj = get_registry_object(object_id)
    except ValueError as exc:
        if str(exc) == "object_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="object_not_found",
            ) from exc
        raise
    return {
        "object_id": obj.object_id,
        "object_state": obj.object_state,
        "anchor_state": obj.anchor_state,
        "composite_hash": obj.composite_hash,
        "namespace_seal": obj.namespace_seal,
        "operator_id": obj.operator_id,
        "license_id": obj.license_id,
        "nft_type": obj.nft_type,
        "iss_timestamp": obj.iss_timestamp,
        "issued_timestamp": obj.issued_timestamp,
        "tx_hash": obj.tx_hash,
        "chain": obj.chain,
        "block_number": obj.block_number,
        "verified": obj.object_state in {ObjectState.ACTIVE, ObjectState.ANCHORED},
    }


@health_router.get("/health")
async def health(
    db: AppendOnlyDatabase = Depends(get_database),
    app_settings: Settings = Depends(get_settings),
) -> dict:
    return {
        "status": "healthy",
        "version": app_settings.registry_version,
        "phases_complete": [1, 2, 3, 4, 5],
        "endpoints_live": [
            "/auth",
            "/batch",
            "/registry",
            "/dispute",
            "/resolve",
        ],
        "total_objects": db.count_objects(),
        "total_batches": db.count_batches(),
        "total_disputes": db.count_disputes(),
        "timestamp": utc_now(),
    }
