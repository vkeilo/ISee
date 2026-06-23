from __future__ import annotations

import json
import traceback

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .block_detector import detect_blocks
from .browser_service import capture_sync, write_json
from .models import Block, Failure, Portal, Profile, RegistrationSnapshot
from .utils import evidence_dir, now_iso, rel_path, timestamp_slug


def capture_portal(session: Session, portal_id: int) -> RegistrationSnapshot:
    portal = session.get(Portal, portal_id)
    if not portal:
        raise ValueError(f"Portal {portal_id} not found")
    stamp = timestamp_slug()
    out_dir = evidence_dir(portal.portal_key, "registration", stamp)
    screenshot = out_dir / "screenshot.png"
    html = out_dir / "page.html"
    raw_blocks = out_dir / "raw_blocks.json"
    captured_at = now_iso()
    try:
        dom = capture_sync(portal.url, screenshot, html)
        blocks = detect_blocks(dom)
        blocks["portal_id"] = portal.id
        blocks["portal_key"] = portal.portal_key
        blocks["captured_at"] = captured_at
        write_json(raw_blocks, blocks)
        snap = RegistrationSnapshot(
            portal_id=portal.id,
            captured_at=captured_at,
            screenshot_path=rel_path(screenshot),
            html_path=rel_path(html),
            raw_blocks_path=rel_path(raw_blocks),
            status="success",
            created_at=now_iso(),
        )
        portal.status = "captured"
        portal.last_registered_at = captured_at
        portal.updated_at = now_iso()
        session.add(snap)
        session.execute(
            update(Failure)
            .where(Failure.portal_id == portal.id, Failure.stage == "capture", Failure.resolved == False)
            .values(resolved=True)
        )
        session.flush()
        return snap
    except Exception as exc:
        log_path = out_dir / "error.log"
        log_path.write_text(traceback.format_exc(), encoding="utf-8")
        snap = RegistrationSnapshot(
            portal_id=portal.id,
            captured_at=captured_at,
            screenshot_path=rel_path(screenshot) if screenshot.exists() else None,
            html_path=rel_path(html) if html.exists() else None,
            raw_blocks_path=None,
            status="failed",
            error_message=str(exc),
            created_at=now_iso(),
        )
        portal.status = "failed"
        portal.updated_at = now_iso()
        session.add(snap)
        session.add(
            Failure(
                portal_id=portal.id,
                failed_at=now_iso(),
                stage="capture",
                error_type=type(exc).__name__,
                error_message=str(exc),
                screenshot_path=snap.screenshot_path,
                html_path=snap.html_path,
                log_path=rel_path(log_path),
                retry_count=0,
                created_at=now_iso(),
            )
        )
        session.flush()
        return snap


def latest_registration(session: Session, portal_id: int) -> RegistrationSnapshot | None:
    return session.scalar(
        select(RegistrationSnapshot)
        .where(RegistrationSnapshot.portal_id == portal_id)
        .order_by(RegistrationSnapshot.id.desc())
    )


def load_raw_blocks(snapshot: RegistrationSnapshot | None) -> dict:
    if not snapshot or not snapshot.raw_blocks_path:
        return {"blocks": []}
    path = snapshot.raw_blocks_path
    from .utils import abs_path

    p = abs_path(path)
    if not p or not p.exists():
        return {"blocks": []}
    return json.loads(p.read_text(encoding="utf-8"))


def save_annotation(session: Session, portal_id: int, assignments: list[dict]) -> None:
    portal = session.get(Portal, portal_id)
    snap = latest_registration(session, portal_id)
    raw = load_raw_blocks(snap)
    by_key = {b["block_key"]: b for b in raw.get("blocks", [])}
    session.execute(delete(Block).where(Block.portal_id == portal_id))
    for item in assignments:
        key = item.get("block_key")
        block = by_key.get(key)
        if not block:
            continue
        bbox = block["bbox"]
        priority = item.get("priority") or "Ignore"
        session.add(
            Block(
                portal_id=portal_id,
                block_key=key,
                admin_label=item.get("admin_label"),
                auto_label=block.get("auto_label"),
                priority=priority,
                monitor_enabled=priority != "Ignore",
                bbox_x=bbox["x"],
                bbox_y=bbox["y"],
                bbox_width=bbox["width"],
                bbox_height=bbox["height"],
                dom_candidates_json=json.dumps(block.get("dom_candidates") or [], ensure_ascii=False),
                monitorability_score=block.get("monitorability_score"),
                confidence=block.get("confidence"),
                created_at=now_iso(),
                updated_at=now_iso(),
            )
        )
    if portal:
        portal.status = "annotated"
        portal.updated_at = now_iso()
    session.flush()


def annotation_summary(session: Session, portal_id: int) -> dict:
    blocks = session.scalars(select(Block).where(Block.portal_id == portal_id)).all()
    counts = {"P1": 0, "P2": 0, "P3": 0, "Ignore": 0}
    for block in blocks:
        counts[block.priority] = counts.get(block.priority, 0) + 1
    return {"portal_id": portal_id, "total_blocks": len(blocks), **counts}


def activate_profile(session: Session, portal_id: int) -> Profile:
    portal = session.get(Portal, portal_id)
    if not portal:
        raise ValueError(f"Portal {portal_id} not found")
    snap = latest_registration(session, portal_id)
    blocks = session.scalars(select(Block).where(Block.portal_id == portal_id).order_by(Block.block_key)).all()
    session.query(Profile).filter(Profile.portal_id == portal_id, Profile.is_active == True).update({"is_active": False})
    out_dir = evidence_dir(portal.portal_key, "registration", timestamp_slug())
    profile_path = out_dir / "profile.json"
    activated_at = now_iso()
    payload = {
        "portal_id": portal.id,
        "portal_key": portal.portal_key,
        "url": portal.url,
        "registered_at": activated_at,
        "screenshot_path": snap.screenshot_path if snap else None,
        "html_path": snap.html_path if snap else None,
        "blocks": [
            {
                "block_id": b.block_key,
                "priority": b.priority,
                "monitor_enabled": b.monitor_enabled,
                "bbox": {"x": b.bbox_x, "y": b.bbox_y, "width": b.bbox_width, "height": b.bbox_height},
                "dom_candidates": json.loads(b.dom_candidates_json or "[]"),
                "admin_label": b.admin_label,
                "auto_label": b.auto_label,
            }
            for b in blocks
        ],
    }
    profile_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    profile = Profile(
        portal_id=portal.id,
        profile_version=1,
        profile_json_path=rel_path(profile_path),
        activated_at=activated_at,
        is_active=True,
        created_at=now_iso(),
    )
    portal.status = "active"
    portal.updated_at = now_iso()
    session.add(profile)
    session.flush()
    return profile
