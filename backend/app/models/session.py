from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class SessionRequest(BaseModel):
    operator_id: str
    license_id: str
    signature: str = Field(
        validation_alias=AliasChoices("signature", "operator_keypair_signature")
    )

    model_config = ConfigDict(extra="forbid")


class AdminLoginRequest(BaseModel):
    username: str
    password: str

    model_config = ConfigDict(extra="forbid")


class SessionRecord(BaseModel):
    session_id: str
    session_token: str
    operator_id: str
    license_id: str
    epoch_id: str
    issued_at: datetime
    expires_at: datetime

    model_config = ConfigDict(extra="forbid")


class SessionResponse(BaseModel):
    session_id: str
    session_token: str
    epoch_id: str
    expires_at: datetime
    operator_id: str
    license_id: str

    model_config = ConfigDict(extra="forbid")


class SessionRevocationResponse(BaseModel):
    session_id: str
    revoked: bool
    revoked_at: datetime

    model_config = ConfigDict(extra="forbid")


class AdminLoginResponse(BaseModel):
    username: str
    admin_token: str
    authority_header: str

    model_config = ConfigDict(extra="forbid")
