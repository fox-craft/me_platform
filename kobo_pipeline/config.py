from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    pg_dsn: str
    kobo_server: str
    kobo_token: str | None
    page_size: int = 1000
    timeout: int = 120
    allow_anonymous: bool = False  # KOBO_ALLOW_ANONYMOUS: read a server without a token (public forms only)


def load_dotenv(path: Path | None = None) -> None:
    """Load KEY=VALUE lines from .env without overriding variables already set. Without a path, ./.env
    (the working directory) and then the pipeline's own .env (next to this package) are read, so
    `python -m kobo_pipeline` finds its settings from the repository root too."""
    paths = [path] if path else [Path(".env"), Path(__file__).resolve().parent / ".env"]
    for candidate in paths:
        if not candidate.exists():
            continue
        for line in candidate.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load() -> Settings:
    load_dotenv()
    dsn = os.environ.get("PG_DSN")
    if not dsn:
        raise SystemExit("PG_DSN is not set (see .env.example)")
    return Settings(
        pg_dsn=dsn,
        kobo_server=os.environ.get("KOBO_SERVER", "https://kf.kobotoolbox.org").rstrip("/"),
        kobo_token=os.environ.get("KOBO_TOKEN") or None,
        page_size=int(os.environ.get("KOBO_PAGE_SIZE", "1000")),
        timeout=int(os.environ.get("KOBO_TIMEOUT", "120")),
        allow_anonymous=os.environ.get("KOBO_ALLOW_ANONYMOUS", "").strip().lower() in ("1", "true", "yes"),
    )
