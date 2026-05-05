import hmac
from typing import Any

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.models.object import ProPrimeObject
from app.services.registry_service import (
    get_object as get_registry_object,
    verify_object as verify_registry_object,
    write_object,
)


router = APIRouter(tags=["registry"])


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


@router.post("/objects", response_model=ProPrimeObject)
def create_object(
    request: Request,
    payload: dict[str, Any] | None = Body(default=None),
    authorization: str | None = Header(default=None, alias="Authorization"),
    settings: Settings = Depends(get_settings),
) -> ProPrimeObject:
    _require_registry_authority(settings, request, authorization)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="payload_required",
        )
    try:
        return write_object(payload)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"missing_field_{exc.args[0]}",
        ) from exc
    except ValueError as exc:
        detail = str(exc)
        if detail == "invalid_namespace_seal":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=detail,
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid_payload",
        ) from exc


@router.get("/objects/{object_id}", response_model=ProPrimeObject)
def read_object(object_id: str) -> ProPrimeObject:
    try:
        return get_registry_object(object_id)
    except ValueError as exc:
        if str(exc) == "object_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="object_not_found",
            ) from exc
        raise


@router.get("/verify/{object_id}")
@limiter.limit("60/minute")
async def verify_object(request: Request, object_id: str) -> dict:
    try:
        return verify_registry_object(object_id)
    except ValueError as exc:
        if str(exc) == "object_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="object_not_found",
            ) from exc
        raise
