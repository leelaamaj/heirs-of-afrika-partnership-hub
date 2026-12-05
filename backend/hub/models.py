from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


STAGES = ("New", "Prospect", "Contacted", "Meeting booked", "Proposal sent",
          "Negotiating", "Confirmed", "Declined")
STATUSES = ("Planned", "In progress", "Delivered", "Canceled")


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class EventEdition(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    timezone: Mapped[str] = mapped_column(String(80))
    accepts_inquiries: Mapped[bool] = mapped_column(Boolean, default=True)


class Staff(Base):
    __tablename__ = "staff"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(160), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class StaffSession(Base):
    __tablename__ = "staff_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class Partnership(Base):
    __tablename__ = "partnerships"
    __table_args__ = (
        CheckConstraint("stage IN " + str(STAGES), name="partnership_stage"),
        CheckConstraint("proposed_cents >= 0 AND proposed_cents <= 99999999999", name="proposed_cents_range"),
        CheckConstraint("agreed_cents >= 0 AND agreed_cents <= 99999999999", name="agreed_cents_range"),
        CheckConstraint("stage != 'Confirmed' OR agreed_cents IS NOT NULL", name="confirmed_amount"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), index=True)
    organization: Mapped[str] = mapped_column(String(100))
    contact_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(160))
    interest: Mapped[str] = mapped_column(String(60))
    message: Mapped[str] = mapped_column(Text, default="")
    stage: Mapped[str] = mapped_column(String(30), default="New")
    owner_id: Mapped[Optional[int]] = mapped_column(ForeignKey("staff.id"))
    next_action: Mapped[str] = mapped_column(String(240), default="")
    follow_up: Mapped[Optional[date]] = mapped_column(Date)
    proposed_cents: Mapped[Optional[int]] = mapped_column(Integer)
    agreed_cents: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    __mapper_args__ = {"version_id_col": version}


class Deliverable(Base):
    __tablename__ = "deliverables"
    __table_args__ = (
        CheckConstraint("status IN " + str(STATUSES), name="deliverable_status"),
        CheckConstraint(
            "status != 'Delivered' OR (proof_url IS NOT NULL AND "
            "(proof_url LIKE 'https://_%' OR proof_url LIKE 'http://_%'))",
            name="delivered_proof",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    partnership_id: Mapped[int] = mapped_column(ForeignKey("partnerships.id"), index=True)
    title: Mapped[str] = mapped_column(String(140))
    status: Mapped[str] = mapped_column(String(25), default="Planned")
    owner_id: Mapped[Optional[int]] = mapped_column(ForeignKey("staff.id"))
    due_on: Mapped[Optional[date]] = mapped_column(Date)
    proof_url: Mapped[Optional[str]] = mapped_column(String(2048))
    notes: Mapped[str] = mapped_column(String(1000), default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    __mapper_args__ = {"version_id_col": version}


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    partnership_id: Mapped[int] = mapped_column(ForeignKey("partnerships.id"), index=True)
    actor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("staff.id"))
    action: Mapped[str] = mapped_column(String(45))
    changes: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class Recap(Base):
    __tablename__ = "recaps"
    __table_args__ = (
        CheckConstraint("source IN ('model', 'simulated', 'template')", name="recap_source"),
        CheckConstraint(
            "(approved_at IS NULL AND approver_id IS NULL) OR "
            "(approved_at IS NOT NULL AND approver_id IS NOT NULL)",
            name="recap_approval",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    partnership_id: Mapped[int] = mapped_column(ForeignKey("partnerships.id"), index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("staff.id"))
    source: Mapped[str] = mapped_column(String(20))
    prompt_version: Mapped[str] = mapped_column(String(30))
    body: Mapped[str] = mapped_column(Text)
    evidence: Mapped[list] = mapped_column(JSON)
    gaps: Mapped[list] = mapped_column(JSON)
    warning: Mapped[Optional[str]] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    approver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("staff.id"))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    __mapper_args__ = {"version_id_col": version}
