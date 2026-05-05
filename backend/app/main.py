from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.routers import auth, batch, dispute, registry, resolution

settings = get_settings()
api_base = settings.api_prefix.rstrip("/")


def with_api_prefix(path: str) -> str:
    if not path.startswith("/"):
        path = f"/{path}"
    return f"{api_base}{path}" if api_base else path

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.trusted_hosts_list,
)
app.add_middleware(GZipMiddleware, minimum_size=1024)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(auth.router, prefix=api_base)
app.include_router(batch.router, prefix=with_api_prefix("batch"))
app.include_router(registry.router, prefix=with_api_prefix("registry"))
app.include_router(dispute.router, prefix=with_api_prefix("dispute"))
app.include_router(resolution.router, prefix=with_api_prefix("resolve"))
app.include_router(resolution.health_router, prefix=api_base)
