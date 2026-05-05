from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class ResolutionType(str, Enum):
    REPLAY = "REPLAY"
    DUPLICATE_MINT = "DUPLICATE_MINT"
    METADATA_DRIFT = "METADATA_DRIFT"
    TRUE_FORK = "TRUE_FORK"
    CORRUPTION = "CORRUPTION"
    ESCALATED = "ESCALATED"


class DecisionBasis(str, Enum):
    ISS_TIMESTAMP = "ISS_TIMESTAMP"
    BLOCK_NUMBER = "BLOCK_NUMBER"
    ESCALATED = "ESCALATED"


class DisputeRecord(BaseModel):
    dispute_id: str
    object_id: str
    object_a_ref: str
    object_b_ref: str
    resolution_type: ResolutionType
    winner_object_id: str | None
    loser_object_id: str | None
    decision_basis: DecisionBasis
    input_hash: str
    audit_hash: str
    created_at: datetime
    escalated: bool = False
    escalation_note: str | None = None

    model_config = ConfigDict(extra="forbid")
