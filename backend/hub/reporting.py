from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import select

from .auth import CurrentStaff, Db
from .models import Deliverable, EventEdition, Partnership
from .records import find

router = APIRouter(prefix="/api")


def event_date(timezone):
    return datetime.now(ZoneInfo(timezone)).date()


@router.get("/events/{event_id}/dashboard")
def dashboard(event_id: int, db: Db, _staff: CurrentStaff):
    event = find(db, EventEdition, event_id)
    today = event_date(event.timezone)
    partnerships = list(db.scalars(select(Partnership).where(Partnership.event_id == event_id).order_by(Partnership.id)))
    commitments = list(db.scalars(
        select(Deliverable).join(Partnership).where(
            Partnership.event_id == event_id, Deliverable.status != "Canceled"
        ).order_by(Deliverable.id)
    ))
    confirmed = [row for row in partnerships if row.stage == "Confirmed"]
    return {
        "as_of": today.isoformat(),
        "timezone": event.timezone,
        "open_ids": [row.id for row in partnerships if row.stage not in {"Confirmed", "Declined"}],
        "overdue_ids": [row.id for row in partnerships if row.stage != "Declined"
                        and row.follow_up and row.follow_up < today],
        "confirmed_ids": [row.id for row in confirmed],
        "confirmed_cents": sum(row.agreed_cents for row in confirmed),
        "commitments": [{"id": row.id, "partnership_id": row.partnership_id,
                         "title": row.title, "status": row.status} for row in commitments],
        "delivered_count": sum(row.status == "Delivered" for row in commitments),
    }
