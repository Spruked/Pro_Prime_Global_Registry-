import base64
import binascii
import hashlib
import hmac
import json
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.core.config import Settings, get_settings


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("utf-8")


def _b64url_decode(value: str) -> bytes:
    padded = value + "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(padded.encode("utf-8"))
    except (binascii.Error, ValueError) as exc:
        raise ValueError("invalid_base64url") from exc


class SecurityService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._token_key = settings.token_signing_key.encode("utf-8")

    @property
    def epoch_days(self) -> int:
        return self._settings.session_epoch_days

    @property
    def epoch_seconds(self) -> int:
        return self._settings.epoch_duration_seconds

    @staticmethod
    def sha256_hex(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @staticmethod
    def operator_claim(operator_id: str, license_id: str, epoch_id: str) -> str:
        return f"{operator_id}:{license_id}:{str(epoch_id)}"

    @staticmethod
    def _decode_public_key(public_key: str) -> bytes | None:
        try:
            decoded = base64.b64decode(public_key, validate=True)
            if len(decoded) == 32:
                return decoded
        except binascii.Error:
            pass
        try:
            decoded = bytes.fromhex(public_key)
        except ValueError:
            return None
        return decoded if len(decoded) == 32 else None

    @staticmethod
    def _decode_signature(signature: str) -> bytes | None:
        try:
            decoded = base64.b64decode(signature, validate=True)
            if len(decoded) == 64:
                return decoded
        except binascii.Error:
            pass
        try:
            decoded = bytes.fromhex(signature)
        except ValueError:
            return None
        return decoded if len(decoded) == 64 else None

    def verify_operator_signature(
        self,
        public_key: str,
        operator_id: str,
        license_id: str,
        epoch_id: str,
        submitted_signature: str,
    ) -> bool:
        key_bytes = self._decode_public_key(public_key)
        signature_bytes = self._decode_signature(submitted_signature)
        if key_bytes is None or signature_bytes is None:
            return False
        claim = self.operator_claim(
            operator_id=operator_id,
            license_id=license_id,
            epoch_id=epoch_id,
        ).encode("utf-8")
        try:
            Ed25519PublicKey.from_public_bytes(key_bytes).verify(signature_bytes, claim)
            return True
        except (InvalidSignature, ValueError):
            return False

    def build_epoch(self, issued_at: datetime) -> tuple[str, datetime]:
        expires_at = issued_at + timedelta(seconds=self.epoch_seconds)
        material = f"{issued_at.isoformat()}:{expires_at.isoformat()}:{uuid4().hex}"
        epoch_id = f"EPOCH-{self.sha256_hex(material)[:24].upper()}"
        return epoch_id, expires_at

    def issue_session_token(
        self,
        *,
        session_id: str,
        operator_id: str,
        license_id: str,
        epoch_id: str,
        issued_at: datetime,
        expires_at: datetime,
    ) -> str:
        payload = {
            "iss": self._settings.token_issuer,
            "session_id": session_id,
            "operator_id": operator_id,
            "license_id": license_id,
            "epoch_id": epoch_id,
            "issued_at": issued_at.isoformat(),
            "expires_at": expires_at.isoformat(),
        }
        payload_bytes = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        payload_b64 = _b64url_encode(payload_bytes)
        signature = hmac.new(
            self._token_key,
            payload_b64.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        signature_b64 = _b64url_encode(signature)
        return f"{payload_b64}.{signature_b64}"

    def verify_session_token(
        self,
        token: str,
        *,
        is_token_revoked: Callable[[str], bool],
    ) -> dict:
        if is_token_revoked(token):
            raise ValueError("token_revoked")

        parts = token.split(".")
        if len(parts) != 2:
            raise ValueError("invalid_token_format")

        payload_b64, provided_signature_b64 = parts
        expected_signature = hmac.new(
            self._token_key,
            payload_b64.encode("utf-8"),
            hashlib.sha256,
        ).digest()

        provided_signature = _b64url_decode(provided_signature_b64)
        if not hmac.compare_digest(expected_signature, provided_signature):
            raise ValueError("invalid_token_signature")

        payload_bytes = _b64url_decode(payload_b64)
        try:
            payload = json.loads(payload_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid_token_payload") from exc

        if payload.get("iss") != self._settings.token_issuer:
            raise ValueError("invalid_token_issuer")

        try:
            expires_at = datetime.fromisoformat(payload["expires_at"])
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError("invalid_token_expiry") from exc

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if utc_now() >= expires_at:
            raise ValueError("token_expired")

        return payload


_security_service = SecurityService(get_settings())


def get_security_service() -> SecurityService:
    return _security_service
