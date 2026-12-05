from datetime import date, datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm.attributes import instance_state

from .models import Activity, Staff


def find(db, model, record_id):
    record = db.get(model, record_id)
    if record is None:
        raise HTTPException(404, "Record not found.")
    return record


def validate_owner(db, owner_id):
    if owner_id is None:
        return
    owner = db.get(Staff, owner_id)
    if owner is None or not owner.active:
        raise HTTPException(422, "Choose an active staff owner.")


def view(record, *excluded):
    result = {}
    for column in instance_state(record).mapper.column_attrs:
        if column.key in excluded:
            continue
        value = getattr(record, column.key)
        result[column.key] = json_value(value)
    return result


def json_value(value):
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc).isoformat()
    return value.isoformat() if isinstance(value, date) else value


def add_activity(db, partnership_id, actor_id, action, changes):
    db.add(Activity(partnership_id=partnership_id, actor_id=actor_id, action=action, changes=changes))


def update_record(record, fields, version):
    if record.version != version:
        raise HTTPException(409, "This record changed. Reload it before saving.")
    changes = {}
    for field, after in fields.items():
        before = getattr(record, field)
        if before != after:
            changes[field] = {"before": json_value(before), "after": json_value(after)}
            setattr(record, field, after)
    return changes
