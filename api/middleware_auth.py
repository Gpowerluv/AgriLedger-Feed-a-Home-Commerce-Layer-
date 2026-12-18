import secrets

from fastapi import Header, HTTPException, status

from api.config import get_api_key


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """API-key guard for data routes.

    - If AGRILEDGER_API_KEY is set (production), every data request requires
      a matching `X-API-Key` header.
    - If unset (local demo), writes are open but a warning is logged.
    """
    expected = get_api_key()
    if not expected:
        return
    if x_api_key is None or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header",
        )


def api_key_configured() -> bool:
    return get_api_key() is not None
