from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class OperatorStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class OperatorRecord(BaseModel):
    operator_id: str
    license_id: str
    status: OperatorStatus = OperatorStatus.ACTIVE
    public_key: str = Field(min_length=32, repr=False)
    created_at: datetime = Field(default_factory=utc_now)

    model_config = ConfigDict(extra="forbid")


class OperatorView(BaseModel):
    operator_id: str
    license_id: str
    status: OperatorStatus
    created_at: datetime

    model_config = ConfigDict(extra="forbid")
