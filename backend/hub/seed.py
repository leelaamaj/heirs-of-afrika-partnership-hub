import os
from datetime import timedelta

from sqlalchemy import select

from .auth import password_hash
from .db import SessionLocal
from .models import Deliverable, EventEdition, Partnership, Staff
from .records import add_activity
from .reporting import event_date


def seed():
    password = os.environ.get("HUB_DEMO_PASSWORD")
    if not password or len(password) < 12:
        raise SystemExit("Set HUB_DEMO_PASSWORD to a local-only password of at least 12 characters.")
    with SessionLocal.begin() as db:
        email = "staff@partnership.example"
        owner = db.scalar(select(Staff).where(Staff.email == email))
        if owner is None:
            owner = Staff(name="Avery Moss", email=email, password_hash=password_hash(password))
            db.add(owner)
            db.flush()
        # Edition name is the seed marker. Do not overwrite any staff edits when rerun.
        name = "Women of Power · Demo edition"
        if db.scalar(select(EventEdition).where(EventEdition.name == name)):
            return
        edition = EventEdition(name=name, timezone="America/Los_Angeles")
        db.add(edition)
        db.flush()
        today = event_date(edition.timezone)
        sample = [
            ("Cloudstep Studio", "New", None, None, None, "", "Brand activation"),
            ("Northstar Atelier", "Proposal sent", 250_000, None, today - timedelta(days=2),
             "Confirm activation scope", "Event sponsorship"),
            ("Juniper Lantern Co.", "Confirmed", 500_000, 475_000, today + timedelta(days=4),
             "Share proof links", "Event sponsorship"),
            ("Solstice Pressroom", "Meeting booked", None, None, today + timedelta(days=2),
             "Discuss editorial coverage", "Media partnership"),
        ]
        for index, (organization, stage, proposed, agreed, due, action, interest) in enumerate(sample, 1):
            row = Partnership(
                event_id=edition.id, organization=organization, contact_name=f"Demo Contact {index}",
                email=f"contact{index}@fictional.example", stage=stage, proposed_cents=proposed,
                agreed_cents=agreed, follow_up=due, next_action=action, interest=interest,
                owner_id=owner.id if stage != "New" else None,
                message="Exploring a partnership for the demo edition.",
            )
            db.add(row)
            db.flush()
            add_activity(db, row.id, owner.id, "Demo record added", {"stage": stage})
            if stage == "Confirmed":
                db.add_all([
                    Deliverable(partnership_id=row.id, title="Logo placement on the event program",
                                status="Delivered", proof_url="https://example.com/proof/event-program",
                                owner_id=owner.id, due_on=today),
                    Deliverable(partnership_id=row.id, title="Sponsor recognition social post",
                                status="In progress", owner_id=owner.id, due_on=today + timedelta(days=3)),
                ])


if __name__ == "__main__":
    seed()
