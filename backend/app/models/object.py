from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class NFTType(str, Enum):
    K_NFT = "K-NFT"
    H_NFT = "H-NFT"
    STANDARD = "Standard"
    PRO_PRIME = "Pro Prime"
    PRO_PRIME_PLUS = "Pro Prime Plus"
    PRO_PRIME_ELITE = "Pro Prime Elite"


class ObjectState(str, Enum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    VERIFIED = "VERIFIED"
    ANCHORED = "ANCHORED"
    ACTIVE = "ACTIVE"
    DISPUTED = "DISPUTED"
    INVALID = "INVALID"
    FROZEN = "FROZEN"


class AnchorState(str, Enum):
    ANCHOR_PENDING = "ANCHOR_PENDING"
    ANCHOR_CONFIRMED = "ANCHOR_CONFIRMED"
    ANCHOR_FAILED = "ANCHOR_FAILED"


class ProPrimeObject(BaseModel):
    object_id: str
    operator_id: str
    license_id: str
    nft_type: NFTType
    certificate_hash: str
    metadata_hash: str
    vault_hash: str
    composite_hash: str
    tx_hash: str | None = None
    chain: str | None = None
    block_number: int | None = None
    anchor_state: AnchorState = AnchorState.ANCHOR_PENDING
    issued_timestamp: datetime
    iss_timestamp: datetime
    signature: str
    namespace_seal: str
    object_state: ObjectState = ObjectState.PENDING_VERIFICATION

    model_config = ConfigDict(extra="forbid")


VALID_TRANSITIONS = {
    ObjectState.PENDING_VERIFICATION: [
        ObjectState.VERIFIED,
        ObjectState.INVALID,
        ObjectState.FROZEN,
    ],
    ObjectState.VERIFIED: [
        ObjectState.ANCHORED,
        ObjectState.ACTIVE,
        ObjectState.INVALID,
        ObjectState.FROZEN,
    ],
    ObjectState.ANCHORED: [ObjectState.ACTIVE, ObjectState.INVALID, ObjectState.FROZEN],
    ObjectState.ACTIVE: [ObjectState.DISPUTED, ObjectState.INVALID, ObjectState.FROZEN],
    ObjectState.DISPUTED: [ObjectState.ACTIVE, ObjectState.INVALID, ObjectState.FROZEN],
    ObjectState.INVALID: [],
    ObjectState.FROZEN: [],
}


def transition_state(obj: ProPrimeObject, new_state: ObjectState) -> ProPrimeObject:
    if new_state not in VALID_TRANSITIONS[obj.object_state]:
        raise ValueError(f"Invalid transition: {obj.object_state} -> {new_state}")
    obj.object_state = new_state
    return obj
