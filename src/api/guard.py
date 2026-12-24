"""Block network access to pricing data unless the caller has the API key."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from ..core.config import get_settings

PROTECTED_PREFIXES = ("/api/", "/docs", "/redoc", "/openapi.json")
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "testclient"}


def _provided_key(request: Request) -> str:
    header = request.headers.get("x-api-key", "").strip()
    if header:
        return header
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return ""


def _direct_loopback(request: Request) -> bool:
    # A proxy on the same machine would also connect from loopback.
    # Forwarding headers mean the socket peer is not the real client.
    if request.headers.get("x-forwarded-for") or request.headers.get("forwarded"):
        return False
    host = request.client.host if request.client else ""
    return host in LOOPBACK_HOSTS


class NetworkGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if not path.startswith(PROTECTED_PREFIXES):
            return await call_next(request)
        if _direct_loopback(request):
            return await call_next(request)
        expected = (get_settings().price_agent_api_key or "").strip()
        provided = _provided_key(request)
        if expected and provided and _same_key(provided, expected):
            return await call_next(request)
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})


def _same_key(provided: str, expected: str) -> bool:
    import hmac

    return hmac.compare_digest(provided.encode(), expected.encode())
