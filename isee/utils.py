from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from .config import settings


def now_iso() -> str:
    return datetime.now(ZoneInfo(settings.default_timezone)).isoformat(timespec="seconds")


def timestamp_slug() -> str:
    return datetime.now(ZoneInfo(settings.default_timezone)).strftime("%Y%m%d_%H%M%S")


def normalize_space(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def slugify(value: str, fallback: str = "portal") -> str:
    parsed = urlparse(value)
    source = parsed.netloc or value
    source = source.lower().replace("www.", "")
    source = re.sub(r"[^a-z0-9]+", "_", source).strip("_")
    return source[:80] or fallback


def hash_key(*parts: object) -> str:
    raw = "|".join(normalize_space(str(part)).lower() for part in parts if part is not None)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def rel_path(path: str | Path | None) -> str | None:
    if not path:
        return None
    p = Path(path)
    try:
        return str(p.relative_to(settings.project_root))
    except ValueError:
        return str(p)


def abs_path(path: str | Path | None) -> Path | None:
    if not path:
        return None
    p = Path(path)
    if p.is_absolute():
        return p
    return settings.project_root / p


def evidence_dir(portal_key: str, kind: str, stamp: str | None = None) -> Path:
    root = settings.evidence_root / "portals" / portal_key / kind
    if stamp:
        root = root / stamp
    root.mkdir(parents=True, exist_ok=True)
    return root
