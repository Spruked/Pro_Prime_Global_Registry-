import hmac

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict

from app.core.config import Settings, get_settings
from app.core.database import AppendOnlyDatabase, get_database
from app.core.rate_limit import limiter
from app.models.dispute import DisputeRecord, ResolutionType
from app.models.object import ObjectState, ProPrimeObject, transition_state
from app.services.arbitrator import resolve_dispute


class DisputeOpenRequest(BaseModel):
    object_a: ProPrimeObject
    object_b: ProPrimeObject

    model_config = ConfigDict(extra="forbid")


router = APIRouter(tags=["dispute"])


def _append_transition_event(
    db: AppendOnlyDatabase,
    *,
    object_id: str,
    new_state: ObjectState,
) -> None:
    obj = db.get_object(object_id)
    if obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="object_not_found",
        )
    if obj.object_state == new_state:
        return
    try:
        transition_state(obj.model_copy(deep=True), new_state)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"invalid_transition_{obj.object_state}_to_{new_state}",
        ) from exc
    db.append_object_state_transition(object_id=object_id, new_state=new_state)


def _persist_dispute_state_events(
    db: AppendOnlyDatabase,
    *,
    record: DisputeRecord,
) -> None:
    if record.resolution_type == ResolutionType.CORRUPTION:
        object_ids = sorted({record.object_a_ref, record.object_b_ref})
        for object_id in object_ids:
            _append_transition_event(db, object_id=object_id, new_state=ObjectState.FROZEN)
            obj = db.get_object(object_id)
            if obj is None:
                continue
            db.append_epoch_flagged_for_investigation(
                dispute_id=record.dispute_id,
                epoch_hint=obj.iss_timestamp.date().isoformat(),
                reason="CORRUPTION detected — manual review required",
            )
        return

    if record.loser_object_id:
        _append_transition_event(
            db,
            object_id=record.loser_object_id,
            new_state=ObjectState.INVALID,
        )
    if record.winner_object_id:
        _append_transition_event(
            db,
            object_id=record.winner_object_id,
            new_state=ObjectState.ACTIVE,
        )


def _require_registry_authority(
    settings: Settings,
    request: Request,
    authorization: str | None,
) -> None:
    token = request.headers.get(settings.authority_token_header)
    if token is None and authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="registry_authority_required",
        )
    if not hmac.compare_digest(token, settings.registry_authority_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="invalid_registry_authority",
        )


@router.post("/open", response_model=DisputeRecord)
def open_dispute(
    request: Request,
    payload: DisputeOpenRequest | None = Body(default=None),
    authorization: str | None = Header(default=None, alias="Authorization"),
    settings: Settings = Depends(get_settings),
    db: AppendOnlyDatabase = Depends(get_database),
) -> DisputeRecord:
    _require_registry_authority(settings, request, authorization)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="payload_required",
        )

    object_a_existing = db.get_object(payload.object_a.object_id)
    if object_a_existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="object_a_not_found",
        )
    object_b_existing = db.get_object(payload.object_b.object_id)
    if object_b_existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="object_b_not_found",
        )

    try:
        record = resolve_dispute(payload.object_a, payload.object_b)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    db.append_dispute_record(record)
    _persist_dispute_state_events(db, record=record)
    return record


@router.get("/audit-log", response_model=list[DisputeRecord])
@limiter.limit("30/minute")
async def get_audit_log(
    request: Request,
    db: AppendOnlyDatabase = Depends(get_database),
) -> list[DisputeRecord]:
    return db.list_disputes()


@router.get("/{dispute_id}", response_model=DisputeRecord)
def get_dispute(
    dispute_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
) -> DisputeRecord:
    record = db.get_dispute(dispute_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="dispute_not_found",
        )
    return record
