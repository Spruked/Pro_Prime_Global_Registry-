from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException, status

from app.core.database import AppendOnlyDatabase
from app.core.security import SecurityService
from app.models.operator import OperatorStatus
from app.models.session import (
    SessionRecord,
    SessionRequest,
    SessionResponse,
    SessionRevocationResponse,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AuthService:
    def __init__(self, db: AppendOnlyDatabase, security: SecurityService) -> None:
        self._db = db
        self._security = security

    def create_session(self, request: SessionRequest) -> SessionResponse:
        operator = self._db.get_operator(request.operator_id)
        if operator is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="operator_not_found",
            )
        if operator.license_id != request.license_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="license_mismatch",
            )
        if operator.status != OperatorStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="operator_not_active",
            )

        now = utc_now()
        epoch_id, expires_at = self._security.build_epoch(now)
        signature_ok = self._security.verify_operator_signature(
            public_key=operator.public_key,
            operator_id=request.operator_id,
            license_id=request.license_id,
            epoch_id=epoch_id,
            submitted_signature=request.signature,
        )
        if not signature_ok:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="invalid_signature",
            )

        existing = self._db.find_active_epoch_session(
            operator_id=request.operator_id,
            license_id=request.license_id,
            now=now,
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="session_epoch_non_renewable_until_expiry",
            )

        session_id = str(uuid4())
        session_token = self._security.issue_session_token(
            session_id=session_id,
            operator_id=request.operator_id,
            license_id=request.license_id,
            epoch_id=epoch_id,
            issued_at=now,
            expires_at=expires_at,
        )

        record = SessionRecord(
            session_id=session_id,
            session_token=session_token,
            operator_id=request.operator_id,
            license_id=request.license_id,
            epoch_id=epoch_id,
            issued_at=now,
            expires_at=expires_at,
        )
        self._db.append_session_issued(record)

        return SessionResponse(
            session_id=record.session_id,
            session_token=record.session_token,
            epoch_id=record.epoch_id,
            expires_at=record.expires_at,
            operator_id=record.operator_id,
            license_id=record.license_id,
        )

    def revoke_session(self, session_id: str) -> SessionRevocationResponse:
        record = self._db.get_session(session_id=session_id)
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="session_not_found",
            )

        revoked_at = self._db.get_session_revocation_time(session_id=session_id)
        if revoked_at is None:
            self._db.append_session_revoked(session_id=session_id)
            self._db.append_token_revoked(token=record.session_token)
            revoked_at = self._db.get_session_revocation_time(session_id=session_id)
            assert revoked_at is not None

        return SessionRevocationResponse(
            session_id=session_id,
            revoked=True,
            revoked_at=revoked_at,
        )

    def verify_session_token(self, token: str) -> dict:
        try:
            return self._security.verify_session_token(
                token,
                is_token_revoked=self._db.is_token_revoked,
            )
        except ValueError as exc:
            if str(exc) == "token_revoked":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="token_revoked",
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(exc),
            ) from exc

    def get_operator_status(self, operator_id: str) -> dict:
        operator = self._db.get_operator_view(operator_id=operator_id)
        if operator is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="operator_not_found",
            )

        return {
            "operator_id": operator.operator_id,
            "license_id": operator.license_id,
            "status": operator.status,
            "created_at": operator.created_at,
        }
