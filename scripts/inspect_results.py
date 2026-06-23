from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from isee.database import session_scope
from isee.models import Failure, ItemEvent, Portal, RegistrationSnapshot, Run


def main() -> None:
    with session_scope() as session:
        portals = session.scalars(select(Portal).order_by(Portal.id)).all()
        captures = session.scalars(select(RegistrationSnapshot)).all()
        runs = session.scalars(select(Run).order_by(Run.id.desc())).all()
        failures = session.scalars(select(Failure).order_by(Failure.id.desc())).all()
        events = session.scalars(select(ItemEvent)).all()
        print(f"portals={len(portals)}")
        print("portal_status=", dict(Counter(p.status for p in portals)))
        print("capture_status=", dict(Counter(c.status for c in captures)))
        print(f"runs={len(runs)}")
        if runs:
            r = runs[0]
            print(
                "latest_run=",
                {
                    "id": r.id,
                    "status": r.status,
                    "total": r.total_portals,
                    "success": r.success_count,
                    "failed": r.failed_count,
                    "new": r.new_count,
                    "disappeared": r.disappeared_count,
                    "title_changed": r.title_changed_count,
                },
            )
        print(f"events={len(events)}")
        print(f"failures={len(failures)}")
        for failure in failures[:10]:
            portal = session.get(Portal, failure.portal_id)
            print(f"failure id={failure.id} portal={portal.url if portal else failure.portal_id} stage={failure.stage} error={failure.error_type}: {failure.error_message}")


if __name__ == "__main__":
    main()
