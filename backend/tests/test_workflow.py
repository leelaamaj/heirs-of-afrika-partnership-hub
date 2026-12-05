from datetime import date
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from hub.main import app
from hub.models import Activity, Deliverable, Partnership, Recap, StaffSession
from hub.recap_provider import ChatCompletionsProvider, get_provider
from hub.reporting import event_date

from conftest import HEADERS, PASSWORD, USER


INQUIRY = {
    "event_id": 1, "organization": "Fictional Sponsor", "contact_name": "Sample Person",
    "email": "contact@sample.example.com", "interest": "Event sponsorship", "message": "Demo inquiry",
}
PROOF = "https://example.com/proof/logo"


def submit(client, **overrides):
    return client.post("/api/inquiries", json={**INQUIRY, **overrides})


def create_partnership(client):
    response = submit(client)
    assert response.status_code == 201, response.text
    rows = client.get("/api/partnerships", params={"event_id": 1}).json()
    return rows[0]


def pipeline(client, row, **changes):
    fields = {key: row[key] for key in ("version", "stage", "owner_id", "follow_up", "next_action", "proposed_cents", "agreed_cents")}
    return client.patch(f"/api/partnerships/{row['id']}", json={**fields, **changes})


def confirm(client):
    row = create_partnership(client)
    response = pipeline(client, row, stage="Confirmed", agreed_cents=125025)
    assert response.status_code == 200, response.text
    return f"/api/partnerships/{row['id']}"


def test_staff_access_and_cookie_revocation(system):
    client, sessions = system
    for path in ("/api/auth/session", "/api/events", "/api/staff", "/api/partnerships?event_id=1",
                 "/api/events/1/dashboard", "/api/partnerships/1/deliverables",
                 "/api/partnerships/1/recaps", "/api/partnerships/1/activity"):
        assert client.get(path).status_code == 401
    assert client.patch("/api/partnerships/1", headers=HEADERS, json={}).status_code == 401
    assert client.post("/api/auth/login", json={"email": USER, "password": PASSWORD}).status_code == 403
    for email, password in ((USER, "incorrect"), ("former@test.example", PASSWORD)):
        assert client.post("/api/auth/login", headers=HEADERS, json={"email": email, "password": password}).status_code == 401
    login = client.post("/api/auth/login", headers=HEADERS, json={"email": USER, "password": PASSWORD})
    assert login.status_code == 200
    cookie = login.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    opaque = client.cookies["hub_session"]
    with sessions() as db:
        record = db.scalar(select(StaffSession))
        assert record.token_hash != opaque
    assert client.get("/api/auth/session").json()["name"] == "Test Reviewer"
    assert client.post("/api/auth/logout").status_code == 403
    assert client.post("/api/auth/logout", headers=HEADERS).status_code == 204
    assert client.get("/api/auth/session", headers={"Cookie": f"hub_session={opaque}"}).status_code == 401


@pytest.mark.parametrize("invalid", [
    {"email": "bad"}, {"organization": "   "}, {"message": "x" * 1201},
    {"interest": "Unknown"}, {"event_id": 2}, {"stage": "Confirmed"},
])
def test_invalid_inquiry_creates_no_record(system, invalid):
    client, sessions = system
    assert submit(client, **invalid).status_code == 422
    with sessions() as db:
        assert db.scalar(select(Partnership)) is None


def test_inquiry_pipeline_timeline_and_persistence(system, staff_client):
    _, sessions = system
    first = create_partnership(staff_client)
    assert first["stage"] == "New"
    assert "email" not in first
    assert pipeline(staff_client, first, stage="Confirmed").status_code == 422
    assert pipeline(staff_client, first, owner_id=2).status_code == 422
    response = pipeline(staff_client, first, stage="Contacted", owner_id=1,
                        follow_up="2026-08-24", next_action="Send overview", proposed_cents=50000)
    assert response.status_code == 200
    assert pipeline(staff_client, first, stage="Negotiating").status_code == 409
    with sessions() as db:
        row = db.get(Partnership, first["id"])
        assert (row.stage, row.owner_id, row.follow_up) == ("Contacted", 1, date(2026, 8, 24))
        history = db.scalars(select(Activity).order_by(Activity.id)).all()
        assert [activity.action for activity in history] == ["Inquiry received", "Pipeline updated"]
        assert history[-1].changes["stage"] == {"before": "New", "after": "Contacted"}
    with TestClient(app) as fresh:
        fresh.post("/api/auth/login", headers=HEADERS, json={"email": USER, "password": PASSWORD})
        persisted = fresh.get(f"/api/partnerships/{first['id']}").json()
        assert persisted["next_action"] == "Send overview"


def test_dashboard_uses_the_event_date_and_links_records(staff_client, monkeypatch):
    import hub.reporting
    monkeypatch.setattr(hub.reporting, "event_date", lambda zone: date(2026, 8, 24))
    overdue = create_partnership(staff_client)
    today = create_partnership(staff_client)
    declined = create_partnership(staff_client)
    pipeline(staff_client, overdue, follow_up="2026-08-23")
    pipeline(staff_client, today, follow_up="2026-08-24")
    pipeline(staff_client, declined, stage="Declined", follow_up="2026-08-23")
    sponsor = confirm(staff_client)
    confirmed = staff_client.get(sponsor).json()
    assert pipeline(staff_client, confirmed, follow_up="2026-08-23").status_code == 200
    deliveries = sponsor + "/deliverables"
    delivered = staff_client.post(deliveries, json={"title": "Logo", "status": "Delivered", "proof_url": PROOF}).json()
    planned = staff_client.post(deliveries, json={"title": "Social"}).json()
    staff_client.post(deliveries, json={"title": "Canceled interview", "status": "Canceled"})
    metrics = staff_client.get("/api/events/1/dashboard").json()
    assert metrics["open_ids"] == [overdue["id"], today["id"]]
    assert metrics["overdue_ids"] == [overdue["id"], confirmed["id"]]
    assert metrics["confirmed_ids"] == [confirmed["id"]]
    assert metrics["confirmed_cents"] == 125025
    assert metrics["delivered_count"] == 1
    assert [row["id"] for row in metrics["commitments"]] == [delivered["id"], planned["id"]]
    assert staff_client.get("/api/events/2/dashboard").json()["open_ids"] == []


def test_event_date_uses_configured_timezone(monkeypatch):
    from datetime import datetime, timezone
    import hub.reporting

    class FixedDateTime:
        @staticmethod
        def now(zone):
            return datetime(2026, 8, 24, 5, tzinfo=timezone.utc).astimezone(zone)

    monkeypatch.setattr(hub.reporting, "datetime", FixedDateTime)
    assert event_date("America/Los_Angeles") == date(2026, 8, 23)
    assert event_date("America/New_York") == date(2026, 8, 24)


def test_delivery_requires_proof_on_create_and_update(system, staff_client):
    _, sessions = system
    path = confirm(staff_client) + "/deliverables"
    for proof in (None, "javascript:alert(1)", "https://user:pass@example.com"):
        response = staff_client.post(path, json={"title": "Logo", "status": "Delivered", "proof_url": proof})
        assert response.status_code == 422
    planned = staff_client.post(path, json={"title": "Logo"}).json()
    request = {"title": "Logo", "version": planned["version"], "status": "Delivered"}
    assert staff_client.patch(f"/api/deliverables/{planned['id']}", json=request).status_code == 422
    assert staff_client.patch(f"/api/deliverables/{planned['id']}", json={**request, "proof_url": PROOF}).status_code == 200
    with pytest.raises(IntegrityError), sessions.begin() as db:
        db.add(Deliverable(partnership_id=planned["partnership_id"], title="No proof", status="Delivered"))


def test_simulated_recap_evidence_and_approved_revision(system, staff_client, monkeypatch):
    _, sessions = system
    monkeypatch.setenv("HUB_RECAP_PROVIDER", "simulated")
    path = confirm(staff_client)
    proof = staff_client.post(path + "/deliverables", json={
        "title": "Logo placed", "status": "Delivered", "proof_url": PROOF,
    }).json()
    incomplete = staff_client.post(path + "/deliverables", json={
        "title": "Social post", "status": "In progress", "proof_url": PROOF,
    }).json()
    recap = staff_client.post(path + "/recaps", json={}).json()
    assert recap["source"] == "simulated"
    assert recap["prompt_version"] == "recap-v1"
    assert recap["evidence"] == [{"deliverable_id": proof["id"], "statement": "Delivered: Logo placed", "proof_url": PROOF}]
    assert recap["gaps"][0]["deliverable_id"] == incomplete["id"]
    assert "Social post" not in recap["body"]
    url = f"/api/recaps/{recap['id']}"
    edited = staff_client.patch(url, json={"body": recap["body"] + "\n\nThank you.", "version": recap["version"]}).json()
    approval = staff_client.post(url + "/approve", json={"version": edited["version"]})
    assert approval.status_code == 200, approval.text
    assert staff_client.patch(url, json={"body": "Try editing", "version": edited["version"] + 1}).status_code == 409
    with sessions() as db:
        row = db.get(Recap, recap["id"])
        assert row.approver_id == 1 and row.approved_at and row.body == edited["body"]
        assert row.evidence == recap["evidence"]


def test_stale_evidence_cannot_be_approved_and_template_still_works(staff_client):
    path = confirm(staff_client)
    row = staff_client.post(path + "/deliverables", json={"title": "Logo"}).json()
    recap = staff_client.post(path + "/recaps", json={}).json()
    assert recap["source"] == "template" and "unavailable" in recap["warning"]
    assert not recap["evidence"] and recap["gaps"]
    staff_client.patch(f"/api/deliverables/{row['id']}", json={
        "version": row["version"], "title": "Logo", "status": "Delivered", "proof_url": PROOF,
    })
    assert staff_client.post(f"/api/recaps/{recap['id']}/approve", json={"version": recap["version"]}).status_code == 409
    template = staff_client.post(path + "/recaps", json={"mode": "template"}).json()
    assert template["source"] == "template" and not template["warning"] and not template["gaps"]
    assert template["evidence"][0]["proof_url"] == PROOF


@pytest.mark.parametrize("failure", ["fabricated", "unknown", "wrong_link", "omitted", "bad_schema", "timeout"])
def test_provider_failure_and_unsupported_claims_fall_back(staff_client, monkeypatch, failure):
    path = confirm(staff_client)
    row = staff_client.post(path + "/deliverables", json={"title": "Logo", "status": "Delivered", "proof_url": PROOF}).json()
    claim = {"deliverable_id": row["id"], "statement": "Delivered: Logo", "proof_url": PROOF}
    claims = [claim]
    if failure == "fabricated":
        claim["statement"] = "One million impressions"
    if failure == "unknown":
        claim["deliverable_id"] += 99
    if failure == "wrong_link":
        claim["proof_url"] = "https://example.com/unsupported"
    if failure == "omitted":
        claims = []
    import json
    body = "invalid" if failure == "bad_schema" else json.dumps({"tone": "concise", "claims": claims})
    request = httpx.Request("POST", "https://provider.example/v1/chat/completions")
    response = httpx.Response(200, request=request, json={"choices": [{"message": {"content": body}}]})
    fake = Mock(side_effect=httpx.ReadTimeout("provider slow")) if failure == "timeout" else Mock(return_value=response)
    monkeypatch.setattr(httpx, "post", fake)
    app.dependency_overrides[get_provider] = lambda: ChatCompletionsProvider(str(request.url), "test-model")
    recap = staff_client.post(path + "/recaps", json={}).json()
    assert recap["source"] == "template" and recap["warning"]
    assert recap["evidence"][0]["proof_url"] == PROOF
    assert "One million" not in recap["body"]
    messages = fake.call_args.kwargs["json"]["messages"]
    assert "prompt v1" in messages[0]["content"]
    assert "contact@" not in messages[1]["content"]


def test_model_adapter_accepts_supported_claims_and_preserves_model_order(staff_client, monkeypatch):
    import json

    path = confirm(staff_client)
    for title in ("Event logo", "Social placement"):
        result = staff_client.post(path + "/deliverables", json={
            "title": title, "proof_url": PROOF, "status": "Delivered",
        })
        assert result.status_code == 201

    def provider_response(endpoint, **options):
        evidence = json.loads(options["json"]["messages"][1]["content"])
        content = json.dumps({"tone": "appreciative", "claims": list(reversed(evidence))})
        return httpx.Response(200, request=httpx.Request("POST", endpoint),
                              json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(httpx, "post", provider_response)
    app.dependency_overrides[get_provider] = lambda: ChatCompletionsProvider(
        "https://provider.example/v1/chat/completions", "test-model",
    )
    response = staff_client.post(path + "/recaps", json={})
    assert response.status_code == 201
    draft = response.json()
    assert draft["source"] == "model" and not draft["warning"]
    assert draft["body"].index("Social placement") < draft["body"].index("Event logo")
    assert len(draft["evidence"]) == 2
