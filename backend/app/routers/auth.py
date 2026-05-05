import hmac

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.database import AppendOnlyDatabase, get_database
from app.core.security import SecurityService, get_security_service
from app.models.session import (
    AdminLoginRequest,
    AdminLoginResponse,
    SessionRequest,
    SessionResponse,
    SessionRevocationResponse,
)
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/admin/login", response_model=AdminLoginResponse)
def admin_login(
    request: AdminLoginRequest,
    settings: Settings = Depends(get_settings),
) -> AdminLoginResponse:
    username_ok = hmac.compare_digest(request.username, settings.admin_username)
    password_ok = hmac.compare_digest(request.password, settings.admin_password)
    if not (username_ok and password_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_admin_credentials",
        )

    return AdminLoginResponse(
        username=settings.admin_username,
        admin_token=settings.registry_authority_token,
        authority_header=settings.authority_token_header,
    )


@router.post(
    "/session",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    request: SessionRequest,
    db: AppendOnlyDatabase = Depends(get_database),
    security: SecurityService = Depends(get_security_service),
) -> SessionResponse:
    service = AuthService(db=db, security=security)
    return service.create_session(request=request)


@router.delete("/session/{session_id}", response_model=SessionRevocationResponse)
def revoke_session(
    session_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
    security: SecurityService = Depends(get_security_service),
) -> SessionRevocationResponse:
    service = AuthService(db=db, security=security)
    return service.revoke_session(session_id=session_id)


@router.get("/operator/{operator_id}")
def get_operator_status(
    operator_id: str,
    db: AppendOnlyDatabase = Depends(get_database),
    security: SecurityService = Depends(get_security_service),
) -> dict:
    service = AuthService(db=db, security=security)
    return service.get_operator_status(operator_id=operator_id)
