from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .auth import CurrentStaff, Db, staff_view
from .models import Activity, EventEdition, Partnership, Staff
from .records import add_activity, find, update_record, validate_owner, view
from .schemas import Inquiry, PartnershipUpdate

router = APIRouter(prefix="/api")


@router.get("/public/events")
def active_events(db: Db):
    return [view(event) for event in db.scalars(
        select(EventEdition).where(EventEdition.accepts_inquiries.is_(True)).order_by(EventEdition.id)
    )]


@router.get("/events")
def events(db: Db, _staff: CurrentStaff):
    return [view(event) for event in db.scalars(select(EventEdition).order_by(EventEdition.id))]


@router.get("/staff")
def staff_directory(db: Db, _staff: CurrentStaff):
    return [{"id": staff.id, "name": staff.name} for staff in db.scalars(
        select(Staff).where(Staff.active.is_(True)).order_by(Staff.name)
    )]


@router.post("/inquiries", status_code=201)
def submit_inquiry(data: Inquiry, db: Db):
    event = db.get(EventEdition, data.event_id)
    if not event or not event.accepts_inquiries:
        raise HTTPException(422, "Choose an edition that accepts inquiries.")
    partnership = Partnership(**data.model_dump())
    db.add(partnership)
    db.flush()
    add_activity(db, partnership.id, None, "Inquiry received", {})
    db.commit()
    return {"message": "Your inquiry was received."}


@router.get("/partnerships")
def list_partnerships(db: Db, _staff: CurrentStaff, event_id: int):
    rows = db.scalars(select(Partnership).where(Partnership.event_id == event_id).order_by(Partnership.id.desc()))
    return [view(row, "email", "message", "contact_name") for row in rows]


@router.get("/partnerships/{partnership_id}")
def get_partnership(partnership_id: int, db: Db, _staff: CurrentStaff):
    return view(find(db, Partnership, partnership_id))


@router.patch("/partnerships/{partnership_id}")
def update_partnership(partnership_id: int, data: PartnershipUpdate, db: Db, staff: CurrentStaff):
    row = find(db, Partnership, partnership_id)
    validate_owner(db, data.owner_id)
    changes = update_record(row, data.model_dump(exclude={"version"}), data.version)
    if changes:
        add_activity(db, partnership_id, staff.id, "Pipeline updated", changes)
        db.commit()
    return view(row)


@router.get("/partnerships/{partnership_id}/activity")
def timeline(partnership_id: int, db: Db, _staff: CurrentStaff):
    find(db, Partnership, partnership_id)
    rows = db.execute(
        select(Activity, Staff.name).outerjoin(Staff, Staff.id == Activity.actor_id)
        .where(Activity.partnership_id == partnership_id).order_by(Activity.id.desc())
    )
    return [dict(view(activity), actor=name or "Public inquiry") for activity, name in rows]
