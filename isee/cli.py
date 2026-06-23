from __future__ import annotations

import argparse

from .database import init_db, session_scope
from .monitor_service import run_monitor
from .portal_service import import_url_list, import_xlsx
from .registration_service import activate_profile, capture_portal, latest_registration, load_raw_blocks, save_annotation


def main() -> None:
    parser = argparse.ArgumentParser(prog="isee")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db")
    p_import = sub.add_parser("import")
    p_import.add_argument("path")
    p_capture = sub.add_parser("capture")
    p_capture.add_argument("--all", action="store_true")
    p_capture.add_argument("--portal-id", type=int)
    p_auto = sub.add_parser("auto-activate")
    p_auto.add_argument("--all", action="store_true")
    p_auto.add_argument("--portal-id", type=int)
    p_monitor = sub.add_parser("monitor")
    p_monitor.add_argument("--portal-id", type=int)
    args = parser.parse_args()

    init_db()
    with session_scope() as session:
        if args.cmd == "init-db":
            print("database initialized")
        elif args.cmd == "import":
            if args.path.endswith(".xlsx"):
                items = import_xlsx(session, __import__("pathlib").Path(args.path))
            else:
                items = import_url_list(session, __import__("pathlib").Path(args.path))
            print(f"imported {len(items)} portals")
        elif args.cmd == "capture":
            from .models import Portal
            from sqlalchemy import select

            portals = session.scalars(select(Portal).order_by(Portal.id)).all() if args.all else [session.get(Portal, args.portal_id)]
            for portal in [p for p in portals if p]:
                snap = capture_portal(session, portal.id)
                session.commit()
                print(f"{portal.id} {portal.url} {snap.status}", flush=True)
        elif args.cmd == "auto-activate":
            from .models import Portal
            from sqlalchemy import select

            portals = session.scalars(select(Portal).order_by(Portal.id)).all() if args.all else [session.get(Portal, args.portal_id)]
            for portal in [p for p in portals if p]:
                snap = latest_registration(session, portal.id)
                raw = load_raw_blocks(snap)
                if not raw.get("blocks"):
                    print(f"{portal.id} {portal.url} skipped no blocks", flush=True)
                    continue
                assignments = []
                for i, block in enumerate(raw.get("blocks", [])):
                    priority = "P1" if i < 3 else "P2" if i < 8 else "P3" if i < 14 else "Ignore"
                    if block.get("auto_label") in {"header_or_navigation", "footer"}:
                        priority = "Ignore"
                    assignments.append({"block_key": block["block_key"], "priority": priority})
                save_annotation(session, portal.id, assignments)
                activate_profile(session, portal.id)
                session.commit()
                print(f"{portal.id} {portal.url} active blocks={len(assignments)}", flush=True)
        elif args.cmd == "monitor":
            run = run_monitor(session, scope="portal" if args.portal_id else "all", portal_id=args.portal_id)
            print(f"run {run.id} {run.status} success={run.success_count} failed={run.failed_count} new={run.new_count}")


if __name__ == "__main__":
    main()
