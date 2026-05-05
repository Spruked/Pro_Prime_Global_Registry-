from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict


class BatchStatus(str, Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    QUARANTINED = "QUARANTINED"
    REJECTED = "REJECTED"


class BatchRecord(BaseModel):
    batch_id: str
    operator_id: str
    license_id: str
    epoch_id: str
    session_token: str
    batch_manifest_hash: str
    status: BatchStatus
    submitted_at: datetime
    verified_at: datetime | None
    discrepancy_log: list[dict[str, Any]] | None
    object_ids: list[str] | None = None

    model_config = ConfigDict(extra="forbid")


class BatchUploadRequest(BaseModel):
    session_token: str | None = None
    encrypted_payload: str
    batch_manifest_hash: str

    model_config = ConfigDict(extra="forbid")


class BatchUploadResponse(BaseModel):
    batch_id: str
    status: BatchStatus
    discrepancy_log: list[dict[str, Any]] | None = None

    model_config = ConfigDict(extra="forbid")


class BatchStatusResponse(BaseModel):
    batch_id: str
    status: BatchStatus
    submitted_at: datetime
    verified_at: datetime | None

    model_config = ConfigDict(extra="forbid")


class BatchReportResponse(BaseModel):
    batch_id: str
    status: BatchStatus
    discrepancy_log: list[dict[str, Any]] | None

    model_config = ConfigDict(extra="forbid")
