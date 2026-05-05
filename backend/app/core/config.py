from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_DEFAULT_TOKEN_SIGNING_KEY = "change-me-in-env"
_DEFAULT_AUTHORITY_TOKEN = "registry-internal-authority-token"
_DEFAULT_ADMIN_USERNAME = "admin"
_DEFAULT_ADMIN_PASSWORD = "admin123!"


class Settings(BaseSettings):
    environment: str = "development"

    app_name: str = "PRO_PRIME_GLOBAL_REGISTRY"
    api_prefix: str = ""
    registry_version: str = "1.0.0"
    registry_name: str = "Pro Prime Global Registry"

    token_issuer: str = "pro-prime-authority"
    token_signing_key: str = _DEFAULT_TOKEN_SIGNING_KEY

    session_epoch_days: int = 7
    epoch_duration_seconds: int = 604800

    registry_vault_key: str = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
    registry_authority_token: str = _DEFAULT_AUTHORITY_TOKEN
    authority_token_header: str = "X-Registry-Authority"

    admin_username: str = _DEFAULT_ADMIN_USERNAME
    admin_password: str = _DEFAULT_ADMIN_PASSWORD

    public_rate_limit: str = "60/minute"
    audit_rate_limit: str = "10/minute"
    batch_anomaly_threshold: int = 10
    batch_anomaly_window_hours: int = 24

    cors_allowed_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,https://certsig.com,https://www.certsig.com"
    )
    trusted_hosts: str = "localhost,127.0.0.1,certsig.com,www.certsig.com"

    seed_demo_data: bool = True
    event_log_path: str = "data/events.jsonl"

    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("environment", mode="before")
    @classmethod
    def validate_environment(cls, value: str) -> str:
        normalized = str(value).strip().lower()
        if normalized not in {"development", "staging", "production", "test"}:
            raise ValueError("environment must be one of development|staging|production|test")
        return normalized

    @staticmethod
    def _parse_csv_list(value: str) -> list[str]:
        return [item.strip() for item in value.split(",") if item.strip()]

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        return self._parse_csv_list(self.cors_allowed_origins)

    @property
    def trusted_hosts_list(self) -> list[str]:
        return self._parse_csv_list(self.trusted_hosts)

    def validate_production_safety(self) -> None:
        if self.environment != "production":
            return

        failures: list[str] = []
        if self.token_signing_key == _DEFAULT_TOKEN_SIGNING_KEY:
            failures.append("TOKEN_SIGNING_KEY is still using the default value")
        if self.registry_authority_token == _DEFAULT_AUTHORITY_TOKEN:
            failures.append("REGISTRY_AUTHORITY_TOKEN is still using the default value")
        if self.admin_username == _DEFAULT_ADMIN_USERNAME:
            failures.append("ADMIN_USERNAME is still using the default value")
        if self.admin_password == _DEFAULT_ADMIN_PASSWORD:
            failures.append("ADMIN_PASSWORD is still using the default value")

        if failures:
            detail = "; ".join(failures)
            raise ValueError(f"unsafe production configuration: {detail}")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production_safety()
    return settings


settings = get_settings()
