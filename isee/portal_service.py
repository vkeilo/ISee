from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Portal
from .utils import now_iso, slugify


def unique_portal_key(session: Session, url: str) -> str:
    base = slugify(url)
    key = base
    i = 2
    while session.scalar(select(Portal).where(Portal.portal_key == key)):
        key = f"{base}_{i}"
        i += 1
    return key


def add_portal(
    session: Session,
    name: str,
    url: str,
    region: str | None = None,
    notes: str | None = None,
) -> Portal:
    existing = session.scalar(select(Portal).where(Portal.url == url))
    if existing:
        return existing
    now = now_iso()
    portal = Portal(
        portal_key=unique_portal_key(session, url),
        name=name.strip() or url,
        url=url.strip(),
        region=region,
        notes=notes,
        status="pending",
        created_at=now,
        updated_at=now,
    )
    session.add(portal)
    session.flush()
    return portal


def import_xlsx(session: Session, path: Path) -> list[Portal]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    imported: list[Portal] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row:
            continue
        name = str(row[0] or "").strip()
        url = str(row[1] or "").strip()
        if url.startswith("http://") or url.startswith("https://"):
            imported.append(add_portal(session, name or url, url))
    return imported


def import_url_list(session: Session, path: Path) -> list[Portal]:
    imported = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        url = raw.strip()
        if not url or url.startswith("#"):
            continue
        if url.startswith("http://") or url.startswith("https://"):
            imported.append(add_portal(session, url, url))
    return imported
