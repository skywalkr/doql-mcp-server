import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Device42Settings:
    base_url: str
    verify_ssl: bool = True
    timeout: float = 30.0
    username: str | None = None
    password: str | None = None
    client_key: str | None = None
    client_secret: str | None = None

    @classmethod
    def from_env(cls) -> "Device42Settings":
        base_url = os.environ.get("API_BASE_URL")
        if not base_url:
            raise RuntimeError("Missing required environment variable: API_BASE_URL")
        verify_ssl = _env_bool("VERIFY_SSL", True)
        timeout = float(os.environ.get("API_TIMEOUT", "30"))

        auth_type = os.environ.get("AUTH_TYPE", "").strip().lower()
        if auth_type == "tauth":
            client_key = os.environ.get("AUTH_CLIENT_ID")
            client_secret = os.environ.get("AUTH_CLIENT_SECRET")
            if not (client_key and client_secret):
                raise RuntimeError("AUTH_CLIENT_ID and AUTH_CLIENT_SECRET must both be set")
            return cls(
                base_url=base_url.rstrip("/"),
                verify_ssl=verify_ssl,
                timeout=timeout,
                client_key=client_key,
                client_secret=client_secret,
            )

        if auth_type == "basic":
            username = os.environ.get("AUTH_USERNAME")
            password = os.environ.get("AUTH_PASSWORD")
            if not (username and password):
                raise RuntimeError("AUTH_USERNAME and AUTH_PASSWORD must both be set")
            return cls(
                base_url=base_url.rstrip("/"),
                verify_ssl=verify_ssl,
                timeout=timeout,
                username=username,
                password=password,
            )

        raise RuntimeError(
            "AUTH_TYPE must be set to 'basic' or 'tauth'"
        )
