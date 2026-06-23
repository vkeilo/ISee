from __future__ import annotations

import json
import shutil
import time
import traceback
from pathlib import Path

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from .browser_service import extract_sync
from .config import settings
from .models import Block, Failure, Item, ItemEvent, PageSnapshot, Portal, Run, SnapshotItem
from .utils import evidence_dir, hash_key, now_iso, normalize_space, rel_path, timestamp_slug


def run_monitor(session: Session, scope: str = "all", portal_id: int | None = None, run_type: str = "manual") -> Run:
    started = time.monotonic()
    portals = active_portals(session, scope, portal_id)
    run = Run(
        run_type=run_type,
        started_at=now_iso(),
        status="running",
        total_portals=len(portals),
        created_at=now_iso(),
    )
    session.add(run)
    session.flush()
    for portal in portals:
        try:
            stats = monitor_portal(session, run, portal)
            run.success_count += 1
            run.new_count += stats.get("new", 0)
            run.disappeared_count += stats.get("disappeared", 0)
            run.title_changed_count += stats.get("title_changed", 0)
            portal.consecutive_failures = 0
            portal.last_check_status = "success"
        except Exception as exc:
            run.failed_count += 1
            portal.consecutive_failures += 1
            portal.last_check_status = "failed"
            record_failure(session, portal, run.id, "monitoring", exc, retry_count=1)
        portal.last_checked_at = now_iso()
        portal.updated_at = now_iso()
        session.flush()
    run.finished_at = now_iso()
    run.duration_seconds = round(time.monotonic() - started, 2)
    if run.failed_count and run.success_count:
        run.status = "partial_failed"
    elif run.failed_count:
        run.status = "failed"
    else:
        run.status = "success"
    cleanup_old_evidence(session, portals)
    session.flush()
    return run


def active_portals(session: Session, scope: str, portal_id: int | None) -> list[Portal]:
    stmt = select(Portal).where(Portal.enabled == True, Portal.status == "active")
    if scope == "portal" and portal_id:
        stmt = stmt.where(Portal.id == portal_id)
    return list(session.scalars(stmt.order_by(Portal.id)))


def monitor_portal(session: Session, run: Run, portal: Portal) -> dict[str, int]:
    blocks = list(
        session.scalars(
            select(Block).where(
                Block.portal_id == portal.id,
                Block.monitor_enabled == True,
                Block.priority.in_(("P1", "P2", "P3")),
            )
        )
    )
    if not blocks:
        raise RuntimeError("No active monitor blocks. Annotate and activate profile first.")
    selectors: list[str] = []
    selector_to_block: dict[str, Block] = {}
    for block in blocks:
        candidates = json.loads(block.dom_candidates_json or "[]")
        for selector in candidates:
            if selector:
                selectors.append(selector)
                selector_to_block[selector] = block
                break
    if not selectors:
        raise RuntimeError("No DOM selectors in active profile.")

    stamp = timestamp_slug()
    out_dir = evidence_dir(portal.portal_key, "monitoring", stamp)
    screenshot = out_dir / "screenshot.png"
    html = out_dir / "page.html"
    items_path = out_dir / "items.json"
    captured_at = now_iso()
    raw_items = extract_sync(portal.url, selectors, screenshot, html)
    normalized = normalize_extracted_items(raw_items, blocks, selectors)
    items_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    snapshot = PageSnapshot(
        run_id=run.id,
        portal_id=portal.id,
        captured_at=captured_at,
        screenshot_path=rel_path(screenshot),
        html_path=rel_path(html),
        items_json_path=rel_path(items_path),
        status="success",
        created_at=now_iso(),
    )
    session.add(snapshot)
    session.flush()
    return persist_items_and_events(session, run, snapshot, portal, normalized, captured_at)


def normalize_extracted_items(raw_items: list[dict], blocks: list[Block], selectors: list[str]) -> list[dict]:
    # Playwright extracts per selector but returns a flat list. For MVP, assign by vertical containment first.
    result = []
    seen = set()
    for position, item in enumerate(raw_items, start=1):
        title = normalize_space(item.get("title"))
        if not title:
            continue
        y = float(item.get("y") or 0)
        x = float(item.get("x") or 0)
        block = find_block_for_point(blocks, x, y) or blocks[0]
        url = item.get("url")
        key = hash_key(block.portal_id, block.id, title, url or "")
        if key in seen:
            continue
        seen.add(key)
        result.append(
            {
                "item_key": key,
                "block_db_id": block.id,
                "block_key": block.block_key,
                "priority": block.priority,
                "title": title[:600],
                "url": url,
                "position": position,
                "raw_text": normalize_space(item.get("raw_text"))[:1200],
            }
        )
    return result


def find_block_for_point(blocks: list[Block], x: float, y: float) -> Block | None:
    for block in blocks:
        if block.bbox_x <= x <= block.bbox_x + block.bbox_width and block.bbox_y <= y <= block.bbox_y + block.bbox_height:
            return block
    return None


def persist_items_and_events(
    session: Session,
    run: Run,
    snapshot: PageSnapshot,
    portal: Portal,
    items: list[dict],
    captured_at: str,
) -> dict[str, int]:
    previous = previous_snapshot_items(session, portal.id, snapshot.id)
    previous_by_key = {item.item_key: item for item in previous}
    previous_by_url = {item.url: item for item in previous if item.url}
    current_keys = set()
    stats = {"new": 0, "existing": 0, "disappeared": 0, "title_changed": 0}
    for data in items:
        current_keys.add(data["item_key"])
        item = session.scalar(select(Item).where(Item.item_key == data["item_key"]))
        event_type = "existing" if data["item_key"] in previous_by_key else "new"
        changed_from = None
        if data.get("url") and data["url"] in previous_by_url and previous_by_url[data["url"]].title != data["title"]:
            event_type = "title_changed"
            changed_from = previous_by_url[data["url"]].title
        if not item:
            item = Item(
                item_key=data["item_key"],
                portal_id=portal.id,
                block_id=data["block_db_id"],
                priority=data["priority"],
                title=data["title"],
                url=data.get("url"),
                first_seen_at=captured_at,
                last_seen_at=captured_at,
                current_status=event_type,
                created_at=now_iso(),
                updated_at=now_iso(),
            )
            session.add(item)
            session.flush()
        else:
            item.title = data["title"]
            item.url = data.get("url")
            item.last_seen_at = captured_at
            item.current_status = event_type
            item.updated_at = now_iso()
        session.add(
            SnapshotItem(
                snapshot_id=snapshot.id,
                item_id=item.id,
                portal_id=portal.id,
                block_id=data["block_db_id"],
                priority=data["priority"],
                title=data["title"],
                url=data.get("url"),
                position=data.get("position"),
                raw_text=data.get("raw_text"),
                item_key=data["item_key"],
                created_at=now_iso(),
            )
        )
        session.add(
            ItemEvent(
                run_id=run.id,
                snapshot_id=snapshot.id,
                item_id=item.id,
                portal_id=portal.id,
                block_id=data["block_db_id"],
                event_type=event_type,
                old_title=changed_from,
                new_title=data["title"],
                old_url=data.get("url") if changed_from else None,
                new_url=data.get("url"),
                created_at=now_iso(),
            )
        )
        stats[event_type] = stats.get(event_type, 0) + 1
    for old in previous:
        if old.item_key not in current_keys:
            item = session.scalar(select(Item).where(Item.item_key == old.item_key))
            if item:
                item.current_status = "disappeared"
                item.updated_at = now_iso()
            session.add(
                ItemEvent(
                    run_id=run.id,
                    snapshot_id=snapshot.id,
                    item_id=item.id if item else old.item_id,
                    portal_id=portal.id,
                    block_id=old.block_id,
                    event_type="disappeared",
                    old_title=old.title,
                    old_url=old.url,
                    created_at=now_iso(),
                )
            )
            stats["disappeared"] += 1
    session.flush()
    return stats


def previous_snapshot_items(session: Session, portal_id: int, current_snapshot_id: int) -> list[SnapshotItem]:
    prev_snapshot = session.scalar(
        select(PageSnapshot)
        .where(
            PageSnapshot.portal_id == portal_id,
            PageSnapshot.status == "success",
            PageSnapshot.id != current_snapshot_id,
        )
        .order_by(PageSnapshot.id.desc())
    )
    if not prev_snapshot:
        return []
    return list(session.scalars(select(SnapshotItem).where(SnapshotItem.snapshot_id == prev_snapshot.id)))


def record_failure(session: Session, portal: Portal, run_id: int | None, stage: str, exc: Exception, retry_count: int = 0) -> None:
    out_dir = evidence_dir(portal.portal_key, "monitoring", timestamp_slug())
    log_path = out_dir / "error.log"
    log_path.write_text(traceback.format_exc(), encoding="utf-8")
    session.add(
        Failure(
            run_id=run_id,
            portal_id=portal.id,
            failed_at=now_iso(),
            stage=stage,
            error_type=type(exc).__name__,
            error_message=str(exc),
            log_path=rel_path(log_path),
            retry_count=retry_count,
            created_at=now_iso(),
        )
    )


def cleanup_old_evidence(session: Session, portals: list[Portal]) -> None:
    keep = settings.keep_monitoring_snapshots
    for portal in portals:
        root = settings.evidence_root / "portals" / portal.portal_key / "monitoring"
        if not root.exists():
            continue
        dirs = sorted([p for p in root.iterdir() if p.is_dir()], reverse=True)
        for stale in dirs[keep:]:
            shutil.rmtree(stale, ignore_errors=True)
