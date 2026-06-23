from __future__ import annotations

import shutil
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db, init_db, session_scope
from .models import Failure, ItemEvent, PageSnapshot, Portal, Run, SnapshotItem
from .monitor_service import run_monitor
from .portal_service import add_portal, import_url_list, import_xlsx
from .registration_service import (
    activate_profile,
    annotation_summary,
    capture_portal,
    latest_registration,
    load_raw_blocks,
    save_annotation,
)
from .utils import abs_path, now_iso

app = FastAPI(title=settings.app_name)
templates = Jinja2Templates(directory=str(settings.project_root / "isee" / "templates"))
app.mount("/static", StaticFiles(directory=str(settings.project_root / "isee" / "static")), name="static")
app.mount("/data", StaticFiles(directory=str(settings.project_root / "data")), name="data")


class PortalCreate(BaseModel):
    name: str
    url: str
    region: str | None = None
    notes: str | None = None


class EnabledPatch(BaseModel):
    enabled: bool


class Assignment(BaseModel):
    block_key: str
    priority: str
    admin_label: str | None = None


class AnnotationPayload(BaseModel):
    assignments: list[Assignment]


class MonitorPayload(BaseModel):
    scope: str = "all"
    portal_id: int | None = None


@app.on_event("startup")
def startup() -> None:
    init_db()
    scheduler = BackgroundScheduler(timezone=settings.default_timezone)
    scheduler.add_job(_scheduled_run, "cron", hour=settings.scheduler_hour, minute=settings.scheduler_minute, id="daily-monitor")
    scheduler.start()
    app.state.scheduler = scheduler


@app.on_event("shutdown")
def shutdown() -> None:
    scheduler = getattr(app.state, "scheduler", None)
    if scheduler:
        scheduler.shutdown(wait=False)


def _scheduled_run() -> None:
    with session_scope() as session:
        run_monitor(session, run_type="scheduled")


@app.get("/", response_class=HTMLResponse)
def home() -> RedirectResponse:
    return RedirectResponse("/portals")


@app.get("/portals", response_class=HTMLResponse)
def portals_page(request: Request, db: Session = Depends(get_db)):
    portals = db.scalars(select(Portal).order_by(Portal.id)).all()
    return templates.TemplateResponse(request, "portals.html", {"portals": portals})


@app.post("/portals/add")
def add_portal_form(
    name: str = Form(...),
    url: str = Form(...),
    region: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    add_portal(db, name, url, region or None, notes or None)
    return RedirectResponse("/portals", status_code=303)


@app.post("/portals/import-file")
def import_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    dest = settings.import_root / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    if dest.suffix.lower() in {".xlsx", ".xlsm"}:
        import_xlsx(db, dest)
    else:
        import_url_list(db, dest)
    return RedirectResponse("/portals", status_code=303)


@app.post("/portals/import-testurls")
def import_testurls(db: Session = Depends(get_db)):
    import_url_list(db, settings.project_root / "testurl_list.txt")
    return RedirectResponse("/portals", status_code=303)


@app.post("/registration/{portal_id}/capture")
def capture_form(portal_id: int, db: Session = Depends(get_db)):
    capture_portal(db, portal_id)
    return RedirectResponse(f"/portals/{portal_id}/annotate", status_code=303)


@app.get("/portals/{portal_id}/annotate", response_class=HTMLResponse)
def annotate_page(portal_id: int, request: Request, db: Session = Depends(get_db)):
    portal = db.get(Portal, portal_id)
    if not portal:
        raise HTTPException(404)
    snap = latest_registration(db, portal_id)
    raw = load_raw_blocks(snap)
    screenshot_url = f"/data/{snap.screenshot_path.removeprefix('data/')}" if snap and snap.screenshot_path else None
    return templates.TemplateResponse(
        request,
        "annotate.html",
        {"portal": portal, "snapshot": snap, "raw": raw, "screenshot_url": screenshot_url},
    )


@app.get("/portals/{portal_id}/confirm", response_class=HTMLResponse)
def confirm_page(portal_id: int, request: Request, db: Session = Depends(get_db)):
    portal = db.get(Portal, portal_id)
    if not portal:
        raise HTTPException(404)
    return templates.TemplateResponse(
        request,
        "confirm.html",
        {"portal": portal, "summary": annotation_summary(db, portal_id)},
    )


@app.post("/portals/{portal_id}/activate")
def activate_form(portal_id: int, db: Session = Depends(get_db)):
    activate_profile(db, portal_id)
    return RedirectResponse("/portals", status_code=303)


@app.post("/monitor/run")
def monitor_form(db: Session = Depends(get_db)):
    run = run_monitor(db)
    return RedirectResponse(f"/runs?run_id={run.id}", status_code=303)


@app.post("/monitor/run/{portal_id}")
def monitor_portal_form(portal_id: int, db: Session = Depends(get_db)):
    run = run_monitor(db, scope="portal", portal_id=portal_id)
    return RedirectResponse(f"/runs?run_id={run.id}", status_code=303)


@app.get("/messages", response_class=HTMLResponse)
def messages_page(
    request: Request,
    portal_id: int | None = None,
    priority: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = (
        select(ItemEvent, Portal)
        .join(Portal, Portal.id == ItemEvent.portal_id)
        .order_by(ItemEvent.id.desc())
        .limit(500)
    )
    if portal_id:
        stmt = stmt.where(ItemEvent.portal_id == portal_id)
    if status:
        stmt = stmt.where(ItemEvent.event_type == status)
    rows = db.execute(stmt).all()
    if priority:
        rows = [row for row in rows if priority == db.scalar(select(SnapshotItem.priority).where(SnapshotItem.item_id == row[0].item_id).order_by(SnapshotItem.id.desc()))]
    portals = db.scalars(select(Portal).order_by(Portal.name)).all()
    return templates.TemplateResponse(
        request,
        "messages.html",
        {"rows": rows, "portals": portals, "filters": {"portal_id": portal_id, "priority": priority, "status": status}},
    )


@app.get("/failures", response_class=HTMLResponse)
def failures_page(request: Request, db: Session = Depends(get_db)):
    rows = db.execute(select(Failure, Portal).join(Portal, Portal.id == Failure.portal_id).order_by(Failure.id.desc())).all()
    return templates.TemplateResponse(request, "failures.html", {"rows": rows})


@app.post("/failures/{failure_id}/resolved")
def resolve_failure_form(failure_id: int, db: Session = Depends(get_db)):
    failure = db.get(Failure, failure_id)
    if failure:
        failure.resolved = True
    return RedirectResponse("/failures", status_code=303)


@app.get("/runs", response_class=HTMLResponse)
def runs_page(request: Request, db: Session = Depends(get_db)):
    runs = db.scalars(select(Run).order_by(Run.id.desc()).limit(100)).all()
    return templates.TemplateResponse(request, "runs.html", {"runs": runs})


@app.get("/api/portals")
def api_portals(db: Session = Depends(get_db)):
    items = db.scalars(select(Portal).order_by(Portal.id)).all()
    return {"items": [portal_to_dict(p) for p in items]}


@app.post("/api/portals")
def api_create_portal(payload: PortalCreate, db: Session = Depends(get_db)):
    return portal_to_dict(add_portal(db, payload.name, payload.url, payload.region, payload.notes))


@app.post("/api/portals/import")
def api_import(file: UploadFile = File(...), db: Session = Depends(get_db)):
    dest = settings.import_root / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    imported = import_xlsx(db, dest)
    return {"count": len(imported)}


@app.patch("/api/portals/{portal_id}/enabled")
def api_enabled(portal_id: int, payload: EnabledPatch, db: Session = Depends(get_db)):
    portal = db.get(Portal, portal_id)
    if not portal:
        raise HTTPException(404)
    portal.enabled = payload.enabled
    portal.status = "disabled" if not payload.enabled else portal.status
    portal.updated_at = now_iso()
    return portal_to_dict(portal)


@app.post("/api/registration/{portal_id}/capture")
@app.post("/api/registration/{portal_id}/recapture")
def api_capture(portal_id: int, db: Session = Depends(get_db)):
    snap = capture_portal(db, portal_id)
    return {"snapshot_id": snap.id, "status": snap.status, "error_message": snap.error_message}


@app.post("/api/registration/{portal_id}/redetect-blocks")
def api_redetect(portal_id: int, db: Session = Depends(get_db)):
    snap = capture_portal(db, portal_id)
    return {"snapshot_id": snap.id, "status": snap.status}


@app.get("/api/registration/{portal_id}/blocks")
def api_blocks(portal_id: int, db: Session = Depends(get_db)):
    snap = latest_registration(db, portal_id)
    raw = load_raw_blocks(snap)
    return {"portal_id": portal_id, "screenshot_url": snap.screenshot_path if snap else None, "blocks": raw.get("blocks", [])}


@app.post("/api/annotation/{portal_id}")
def api_annotation(portal_id: int, payload: AnnotationPayload, db: Session = Depends(get_db)):
    save_annotation(db, portal_id, [a.model_dump() for a in payload.assignments])
    return annotation_summary(db, portal_id)


@app.get("/api/annotation/{portal_id}/summary")
def api_annotation_summary(portal_id: int, db: Session = Depends(get_db)):
    return annotation_summary(db, portal_id)


@app.post("/api/annotation/{portal_id}/activate")
def api_activate(portal_id: int, db: Session = Depends(get_db)):
    profile = activate_profile(db, portal_id)
    return {"profile_id": profile.id, "status": "active"}


@app.post("/api/monitor/run")
def api_monitor(payload: MonitorPayload, db: Session = Depends(get_db)):
    run = run_monitor(db, scope=payload.scope, portal_id=payload.portal_id)
    return {"run_id": run.id, "status": run.status}


@app.get("/api/runs")
def api_runs(db: Session = Depends(get_db)):
    return {"items": [run_to_dict(r) for r in db.scalars(select(Run).order_by(Run.id.desc()).limit(100)).all()]}


@app.get("/api/runs/{run_id}")
def api_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(404)
    snapshots = db.scalars(select(PageSnapshot).where(PageSnapshot.run_id == run_id)).all()
    return {**run_to_dict(run), "snapshots": [snapshot_to_dict(s) for s in snapshots]}


@app.get("/api/messages")
def api_messages(portal_id: int | None = None, priority: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(ItemEvent, Portal).join(Portal, Portal.id == ItemEvent.portal_id).order_by(ItemEvent.id.desc()).limit(500)
    if portal_id:
        stmt = stmt.where(ItemEvent.portal_id == portal_id)
    if status:
        stmt = stmt.where(ItemEvent.event_type == status)
    out = []
    for event, portal in db.execute(stmt).all():
        snap_item = db.scalar(select(SnapshotItem).where(SnapshotItem.item_id == event.item_id).order_by(SnapshotItem.id.desc()))
        if priority and (not snap_item or snap_item.priority != priority):
            continue
        out.append(
            {
                "id": event.id,
                "portal_name": portal.name,
                "priority": snap_item.priority if snap_item else None,
                "status": event.event_type,
                "title": event.new_title or event.old_title,
                "url": event.new_url or event.old_url,
                "captured_at": event.created_at,
            }
        )
    return {"items": out}


@app.get("/api/snapshots/{snapshot_id}/items")
def api_snapshot_items(snapshot_id: int, db: Session = Depends(get_db)):
    rows = db.scalars(select(SnapshotItem).where(SnapshotItem.snapshot_id == snapshot_id).order_by(SnapshotItem.priority, SnapshotItem.position)).all()
    return {"items": [snapshot_item_to_dict(r) for r in rows]}


@app.get("/api/failures")
def api_failures(db: Session = Depends(get_db)):
    rows = db.execute(select(Failure, Portal).join(Portal, Portal.id == Failure.portal_id).order_by(Failure.id.desc())).all()
    return {"items": [{**failure_to_dict(f), "portal_name": p.name} for f, p in rows]}


@app.patch("/api/failures/{failure_id}/resolved")
def api_resolve_failure(failure_id: int, db: Session = Depends(get_db)):
    failure = db.get(Failure, failure_id)
    if not failure:
        raise HTTPException(404)
    failure.resolved = True
    return failure_to_dict(failure)


def portal_to_dict(portal: Portal) -> dict:
    return {
        "id": portal.id,
        "portal_key": portal.portal_key,
        "name": portal.name,
        "url": portal.url,
        "region": portal.region,
        "notes": portal.notes,
        "enabled": portal.enabled,
        "status": portal.status,
        "last_checked_at": portal.last_checked_at,
        "last_check_status": portal.last_check_status,
        "consecutive_failures": portal.consecutive_failures,
    }


def run_to_dict(run: Run) -> dict:
    return {k: getattr(run, k) for k in ("id", "run_type", "started_at", "finished_at", "status", "total_portals", "success_count", "failed_count", "new_count", "disappeared_count", "title_changed_count", "duration_seconds")}


def snapshot_to_dict(snapshot: PageSnapshot) -> dict:
    return {k: getattr(snapshot, k) for k in ("id", "run_id", "portal_id", "captured_at", "screenshot_path", "html_path", "items_json_path", "status", "error_message")}


def snapshot_item_to_dict(item: SnapshotItem) -> dict:
    return {k: getattr(item, k) for k in ("id", "snapshot_id", "portal_id", "block_id", "priority", "title", "url", "position", "raw_text", "item_key")}


def failure_to_dict(failure: Failure) -> dict:
    return {k: getattr(failure, k) for k in ("id", "run_id", "portal_id", "failed_at", "stage", "error_type", "error_message", "screenshot_path", "html_path", "log_path", "retry_count", "resolved")}
