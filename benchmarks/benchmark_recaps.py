"""Measure the local recap API using a disposable SQLite database and fictional records."""
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from secrets import token_urlsafe
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
SPONSORS = 24


def latency(samples):
    return {
        "median_ms": round(median(samples), 2),
        "p95_ms": round(sorted(samples)[math.ceil(len(samples) * 0.95) - 1], 2),
    }


def benchmark(database):
    sys.path.insert(0, str(BACKEND))
    os.environ.update(
        HUB_DATABASE_URL=f"sqlite:///{database}",
        HUB_SECURE_COOKIE="0",
        HUB_RECAP_PROVIDER="simulated",
    )

    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient
    from httpx import ReadTimeout
    from sqlalchemy import select

    from hub.auth import password_hash
    from hub.db import SessionLocal, engine
    from hub.main import app
    from hub.models import Deliverable, EventEdition, Partnership, Recap, Staff
    from hub.recap_provider import get_provider

    class MockTimeout:
        source = "model"

        def generate(self, _evidence):
            raise ReadTimeout("Synthetic provider timeout")

    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
    password = token_urlsafe(18)
    cases = {}
    with SessionLocal.begin() as db:
        edition = EventEdition(name="Fictional benchmarking edition", timezone="America/Los_Angeles")
        staff = Staff(name="Benchmark reviewer", email="reviewer@benchmark.example", password_hash=password_hash(password))
        db.add_all([edition, staff])
        db.flush()
        for index in range(SPONSORS):
            size = index % 3 + 1
            partnership = Partnership(
                event_id=edition.id, organization=f"Fictional Sponsor {index + 1:02}",
                contact_name="Fictional contact", email="contact@benchmark.example",
                interest="Event sponsorship", stage="Confirmed", agreed_cents=125000, owner_id=staff.id,
            )
            db.add(partnership)
            db.flush()
            completed = [
                Deliverable(
                    partnership_id=partnership.id, title=f"Completed commitment {number + 1}",
                    status="Delivered", proof_url=f"https://example.com/proof/{index + 1}/{number + 1}",
                )
                for number in range(size * 3)
            ]
            incomplete = [
                Deliverable(partnership_id=partnership.id, title=f"Pending commitment {number + 1}")
                for number in range(size)
            ]
            canceled = Deliverable(partnership_id=partnership.id, title="Canceled commitment", status="Canceled")
            db.add_all([*completed, *incomplete, canceled])
            db.flush()
            cases[partnership.id] = (
                {row.id: row.proof_url for row in completed},
                {row.id for row in incomplete},
            )

    def generate(client, partnership_id, expected_links, expected_gaps, expected_source):
        start = perf_counter_ns()
        response = client.post(f"/api/partnerships/{partnership_id}/recaps", json={"mode": "draft"})
        elapsed_ms = (perf_counter_ns() - start) / 1_000_000
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["source"] == expected_source
        assert bool(data["warning"]) == (expected_source == "template")
        assert len(data["evidence"]) == len(expected_links)
        assert {record["deliverable_id"]: record["proof_url"] for record in data["evidence"]} == expected_links
        assert len(data["gaps"]) == len(expected_gaps)
        assert {record["deliverable_id"] for record in data["gaps"]} == expected_gaps
        assert data["body"].count("\nProof: ") == len(expected_links)
        assert all(f"Proof: {link}" in data["body"].splitlines() for link in expected_links.values())
        assert "Pending commitment" not in data["body"] and "Canceled commitment" not in data["body"]
        return data, elapsed_ms

    simulated_latencies, fallback_latencies, approvals = [], [], set()
    with TestClient(app, headers={"X-Hub-Request": "1"}) as client:
        login = client.post("/api/auth/login", json={"email": "reviewer@benchmark.example", "password": password})
        assert login.status_code == 200, login.text
        for partnership_id, (links, gaps) in cases.items():
            draft, duration = generate(client, partnership_id, links, gaps, "simulated")
            simulated_latencies.append(duration)
            approved = client.post(f"/api/recaps/{draft['id']}/approve", json={"version": draft["version"]})
            assert approved.status_code == 200, approved.text
            assert approved.json()["approved_at"]
            approvals.add(draft["id"])

        app.dependency_overrides[get_provider] = MockTimeout
        try:
            for partnership_id, (links, gaps) in cases.items():
                _, duration = generate(client, partnership_id, links, gaps, "template")
                fallback_latencies.append(duration)
        finally:
            app.dependency_overrides.pop(get_provider, None)

    with SessionLocal() as db:
        approved = db.scalars(select(Recap.id).where(Recap.approved_at.is_not(None))).all()
        assert set(approved) == approvals
    engine.dispose()

    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    return {
        "commit": commit,
        "measurement_scope": "Sequential in-process FastAPI TestClient calls, local SQLite, simulated model and immediate mocked timeouts. Draft request time includes persistence. Human time, networking, live model latency, and production throughput are outside scope.",
        "fictional_sponsors": len(cases),
        "simulated_drafts_generated": len(simulated_latencies),
        "evidence_links_matched": sum(len(links) for links, _ in cases.values()),
        "incomplete_commitments_flagged": sum(len(gaps) for _, gaps in cases.values()),
        "canceled_commitments_excluded": len(cases),
        "test_approvals_persisted": len(approvals),
        "mocked_provider_timeouts": len(cases),
        "fallback_templates_generated": len(fallback_latencies),
        "simulated_draft_request_latency": latency(simulated_latencies),
        "fallback_request_latency_after_immediate_mock_failure": latency(fallback_latencies),
    }


if __name__ == "__main__":
    with TemporaryDirectory(prefix="hub-impact-") as temp:
        print(json.dumps(benchmark(Path(temp) / "benchmark.db"), indent=2))
