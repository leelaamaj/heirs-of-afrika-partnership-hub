from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .auth import CurrentStaff, Db
from .models import Deliverable, Partnership
from .records import add_activity, find, update_record, validate_owner, view
from .schemas import DeliverableInput, DeliverableUpdate

router = APIRouter(prefix="/api")


def get_deliverables(db, partnership_id):
    return list(db.scalars(select(Deliverable).where(
        Deliverable.partnership_id == partnership_id).order_by(Deliverable.id)))


@router.get("/partnerships/{partnership_id}/deliverables")
def list_deliverables(partnership_id: int, db: Db, _staff: CurrentStaff):
    find(db, Partnership, partnership_id)
    return [view(row) for row in get_deliverables(db, partnership_id)]


@router.post("/partnerships/{partnership_id}/deliverables", status_code=201)
def create_deliverable(partnership_id: int, data: DeliverableInput, db: Db, staff: CurrentStaff):
    partnership = find(db, Partnership, partnership_id)
    if partnership.stage != "Confirmed":
        raise HTTPException(409, "Confirm the sponsorship before adding commitments.")
    validate_owner(db, data.owner_id)
    fields = data.model_dump(mode="json", exclude={"due_on"}) | {"due_on": data.due_on}
    row = Deliverable(partnership_id=partnership_id, **fields)
    db.add(row)
    db.flush()
    add_activity(db, partnership_id, staff.id, "Deliverable added",
                 {"deliverable_id": row.id, "title": row.title, "status": row.status})
    db.commit()
    return view(row)


@router.patch("/deliverables/{deliverable_id}")
def update_deliverable(deliverable_id: int, data: DeliverableUpdate, db: Db, staff: CurrentStaff):
    row = find(db, Deliverable, deliverable_id)
    validate_owner(db, data.owner_id)
    fields = data.model_dump(mode="json", exclude={"due_on", "version"}) | {"due_on": data.due_on}
    changes = update_record(row, fields, data.version)
    if changes:
        add_activity(db, row.partnership_id, staff.id, "Deliverable updated",
                     {"deliverable_id": row.id, "title": row.title, **changes})
        db.commit()
    return view(row)
