from typing import Annotated, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import HttpUrl, TypeAdapter, ValidationError
from sqlalchemy import select, text

from .auth import CurrentStaff, Db
from .deliverables import get_deliverables
from .models import Partnership, Recap, utc_now
from .recap_provider import PROMPT_VERSION, RecapProvider, get_provider, verify_claims
from .records import add_activity, find, update_record, view
from .schemas import RecapEdit, RecapRequest, Revision

router = APIRouter(prefix="/api")
Provider = Annotated[Optional[RecapProvider], Depends(get_provider)]
proof_parser = TypeAdapter(HttpUrl)


def evidence_for(db, partnership_id):
    evidence, gaps = [], []
    for row in get_deliverables(db, partnership_id):
        if row.status == "Canceled":
            continue
        reason = "Commitment is incomplete" if row.status != "Delivered" else None
        if not reason:
            try:
                proof = proof_parser.validate_python(row.proof_url)
                if proof.username or proof.password:
                    reason = "Missing valid proof link"
            except ValidationError:
                reason = "Missing valid proof link"
        if reason:
            gaps.append({"deliverable_id": row.id, "title": row.title, "reason": reason})
        else:
            evidence.append({"deliverable_id": row.id, "statement": f"Delivered: {row.title}",
                             "proof_url": str(proof)})
    return evidence, gaps


def render_body(organization, evidence, tone):
    opening = (
        f"Thank you, {organization}, for your partnership. Here is a recap of the commitments delivered."
        if tone == "appreciative" else f"Partnership recap for {organization}"
    )
    claims = [f"{item['statement']}\nProof: {item['proof_url']}" for item in evidence]
    return "\n\n".join([opening, *(claims or ["No completed commitments with proof are on record."])])


@router.get("/partnerships/{partnership_id}/recaps")
def list_recaps(partnership_id: int, db: Db, _staff: CurrentStaff):
    find(db, Partnership, partnership_id)
    return [view(row) for row in db.scalars(
        select(Recap).where(Recap.partnership_id == partnership_id).order_by(Recap.id.desc())
    )]


@router.post("/partnerships/{partnership_id}/recaps", status_code=201)
def create_recap(partnership_id: int, data: RecapRequest, db: Db, staff: CurrentStaff, provider: Provider):
    partnership = find(db, Partnership, partnership_id)
    if partnership.stage != "Confirmed":
        raise HTTPException(409, "Confirm the sponsorship before generating a recap.")
    evidence, gaps = evidence_for(db, partnership_id)
    source, tone, warning, ordered = "template", "concise", None, evidence
    if data.mode == "draft":
        if provider is None:
            warning = "Model unavailable. A plain template was generated."
        else:
            try:
                output = provider.generate(evidence)
                verify_claims(output, evidence)
                ordered = [claim.model_dump() for claim in output.claims]
                source, tone = provider.source, output.tone
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
                warning = "Model output could not be used. A plain template was generated."
    row = Recap(
        partnership_id=partnership_id, created_by=staff.id, source=source, prompt_version=PROMPT_VERSION,
        body=render_body(partnership.organization, ordered, tone),
        evidence=evidence, gaps=gaps, warning=warning,
    )
    db.add(row)
    db.flush()
    add_activity(db, partnership_id, staff.id, "Recap generated", {"recap_id": row.id, "source": source})
    db.commit()
    return view(row)


def editable_recap(db, recap_id):
    row = find(db, Recap, recap_id)
    if row.approved_at:
        raise HTTPException(409, "Approved recaps are read-only. Generate another draft to revise.")
    return row


@router.patch("/recaps/{recap_id}")
def edit_recap(recap_id: int, data: RecapEdit, db: Db, staff: CurrentStaff):
    row = editable_recap(db, recap_id)
    if update_record(row, {"body": data.body}, data.version):
        add_activity(db, row.partnership_id, staff.id, "Recap edited", {"recap_id": recap_id})
        db.commit()
    return view(row)


@router.post("/recaps/{recap_id}/approve")
def approve_recap(recap_id: int, data: Revision, db: Db, staff: CurrentStaff):
    # Serialize this SQLite write with commitment changes while confirming the snapshot.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    row = editable_recap(db, recap_id)
    partnership = find(db, Partnership, row.partnership_id)
    if partnership.stage != "Confirmed":
        raise HTTPException(409, "Confirm the sponsorship before approving a recap.")
    evidence, gaps = evidence_for(db, row.partnership_id)
    if evidence != row.evidence or gaps != row.gaps:
        raise HTTPException(409, "Commitment records changed. Generate a fresh draft before approval.")
    update_record(row, {"approved_at": utc_now(), "approver_id": staff.id}, data.version)
    add_activity(db, row.partnership_id, staff.id, "Recap approved", {"recap_id": recap_id})
    db.commit()
    return view(row)
