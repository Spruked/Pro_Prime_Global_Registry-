from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LicenseStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class LicenseRecord(BaseModel):
    license_id: str
    status: LicenseStatus = LicenseStatus.ACTIVE
    created_at: datetime = Field(default_factory=utc_now)

    model_config = ConfigDict(extra="forbid")
