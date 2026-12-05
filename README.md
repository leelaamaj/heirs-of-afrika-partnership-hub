# Heirs of Afrika Partnership Hub

A full-stack and AI engineering portfolio project for the International Women of Power sponsorship workflow. Prospective sponsors submit inquiries. Staff handle follow-up, record commitments, see which records drive event metrics, and approve evidence-linked sponsor recaps. The demo uses fictional contacts, organizations, amounts, and proof URLs.

## What the demo proved

A local benchmark processed **24 fictional sponsors** using the simulated recap provider and a disposable SQLite database.

| Measure | Verified result |
| --- | --- |
| Recap drafting | **24 of 24** sponsors got a draft. |
| Evidence matching | **144 of 144** proof links matched their source records. |
| Follow-up visibility | **48 of 48** incomplete commitments were flagged for review. |
| Approval persistence | **24 of 24** test approvals persisted in SQLite. |
| Provider failure | **24 of 24** mocked timeouts produced a plain-template recap with the same evidence. |

These figures measure the demo workflow. Staff time savings and on-time recap delivery are proposed pilot metrics. [Impact brief and pilot scorecard](docs/impact-brief.md) · [Raw benchmark results](benchmarks/results.json) · [Reproduce the benchmark](docs/impact-brief.md#reproduce-the-benchmark)

## Screenshots

| Sponsor inquiry on mobile | Staff event dashboard |
| --- | --- |
| ![Mobile sponsor inquiry form](docs/screenshots/public-inquiry-mobile.png) | ![Dashboard with metric filters, a pipeline table, and an activity timeline](docs/screenshots/staff-dashboard.png) |

![Approved simulated recap showing a completed deliverable, proof and an incomplete commitment](docs/screenshots/approved-recap.png)

## Run locally

Requires Python 3.12 and Node.js 22 or newer on a maintained release. Run the following from the repository root.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
../.venv/bin/python -m alembic upgrade head
```

Set a local-only password of at least 12 characters and seed the fictional edition. Both examples below prompt without echoing the password.

```bash
# zsh
read -rs "HUB_DEMO_PASSWORD?Local demo password: "
export HUB_DEMO_PASSWORD
```

```bash
# bash
read -rsp 'Local demo password: ' HUB_DEMO_PASSWORD
export HUB_DEMO_PASSWORD
```

Then start the API from `backend/`.

```bash
../.venv/bin/python -m hub.seed
unset HUB_DEMO_PASSWORD
HUB_RECAP_PROVIDER=simulated ../.venv/bin/python -m uvicorn hub.main:app --host 127.0.0.1 --port 8000
```

In a second terminal at the repository root, start the web app.

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open [the sponsor inquiry](http://127.0.0.1:5173/) or [the staff workspace](http://127.0.0.1:5173/staff). The demo account is `staff@partnership.example` with the password you supplied on the first seed. Rerunning the seed keeps existing rows and the original password. For a fresh fixture use a new `HUB_DATABASE_URL` and apply Alembic again. The default database is `backend/hub.db`.

## Five-minute demo

| Time | Action | What to look for |
| --- | --- | --- |
| 0:00 | Submit an inquiry for a fictional sponsor. Use an address such as `contact@orchard.example.com`. | The receipt appears after the API saves the inquiry. |
| 0:45 | Sign in and open the new record. Assign Avery Moss, enter a next action and follow-up date, and change the stage to Contacted. | The activity timeline records each changed field, its previous value, the actor, and the timestamp. |
| 1:35 | Set the stage to Confirmed, enter an agreed amount, and save. Open Confirmed sponsorships on the dashboard. | The metric filters to contributing partnerships and shows each agreed amount. |
| 2:20 | Add one Delivered commitment with `https://example.com/proof/program-logo` and one Planned commitment. | Delivered requires a valid proof URL. Delivery progress links to the commitments counted. |
| 3:20 | Choose Generate draft. Review the evidence and gaps, edit the text, save, and approve. | The draft is labeled Simulated AI. Approval stores the evidence snapshot and approver. Reload to see the approved version. |
| 4:30 | Choose Generate plain template or restart the API with `HUB_RECAP_PROVIDER=off` and choose Generate draft. | Both routes produce a usable plain recap from the same evidence. Model unavailability is visible in the second case. |

## Architecture

```mermaid
flowchart LR
    Sponsor[Sponsor inquiry] --> Web[React and TypeScript]
    Staff[Staff workspace] --> Web
    Web -->|Same-origin JSON and staff cookie| API[FastAPI routes and Pydantic input]
    API --> Sessions[Staff sessions]
    API --> Pipeline[Partnerships and activity]
    API --> Commitments[Deliverables]
    API --> Reports[Event reporting]
    API --> Recaps[Recap workflow]
    Sessions --> DB[(SQLAlchemy and SQLite)]
    Pipeline --> DB
    Commitments --> DB
    Reports --> DB
    Recaps -->|Evidence and approval snapshot| DB
    Recaps -->|Evidence only| Adapter[Provider adapter and recap-v1]
    Adapter --> Validator[Schema and exact claim validation]
    Validator --> Recaps
    Migrations[Alembic migrations] --> DB
```

The browser submits to `/api/inquiries` and uses same-origin staff routes for pipeline updates, deliverables, reports, and recaps. The staff session uses an opaque HttpOnly cookie whose hash and expiry live in SQLite. Staff mutations require the Hub request header. Database constraints protect foreign keys, stages, statuses, confirmed amounts, and the proof requirement. Optimistic versions prevent stale edits. Staff actions and their activity entries commit together. [API reference and acceptance criteria](docs/spec.md)

Dashboard metrics use the selected edition’s timezone. Open inquiries are partnership records before Confirmed or Declined. Overdue follow-ups are dated before today and exclude Declined records. Confirmed sponsorships sum agreed USD cents. Delivery progress counts Delivered commitments over all uncanceled commitments in the edition.

## Recap provider modes

| Mode | Behavior |
| --- | --- |
| `off` (default) | Generate draft falls back to a plain template. The core workflow requires no model credentials. |
| `simulated` | Deterministic output passes through the same schema and claim checks, and the UI labels it **Simulated AI draft**. |
| `chat` | Start the API with `HUB_RECAP_PROVIDER=chat`, `HUB_RECAP_ENDPOINT` set to the approved provider’s Chat Completions URL, and `HUB_RECAP_MODEL` set to a model that supports JSON object responses. Supply `HUB_RECAP_API_KEY` in the server environment if the provider requires it. |

The model selects a supported tone and orders claims. Each claim must match its supplied deliverable ID, statement, and proof URL exactly, and each source must appear once. Fixed server copy surrounds the claims. Incomplete commitments and missing evidence appear as gaps and are excluded from the model’s input. Human edits remain visible in the approved revision and staff review those edits against the snapshot. Proof URLs are validated for format. Staff verify the underlying assets.

The provider adapter was exercised with mocked HTTP responses. This handoff uses fictional data and simulated output. The app has no public deployment or company pilot.

## Verification

Run the checks from a fresh checkout after setup.

```bash
# From backend/
../.venv/bin/python -m alembic check
../.venv/bin/python -m pytest -q

# From frontend/
npm ci
npm run build
npx playwright install chromium
npm run test:e2e
```

Playwright starts both servers with an isolated SQLite database and removes that fixture when the run ends. Set `HUB_CAPTURE_SCREENSHOTS=1` when running the test to refresh the README images. GitHub Actions runs migrations, backend integration tests, the frontend type check and build, and the Chromium flow on pull requests and pushes to `main`.

### Verified checks

| Check | Local result |
| --- | --- |
| Alembic upgrade, schema check, downgrade, and re-upgrade | Passed on a disposable SQLite database |
| Seed run twice | Passed with one edition, one staff account, and four fictional partnerships |
| `python -m pytest -q` | 20 passed. Starlette emitted a test-client deprecation warning. |
| `npm run build` | TypeScript and Vite passed |
| `npm run test:e2e` | One Chromium workflow passed from mobile inquiry through desktop recap approval and reload |
| In-app browser smoke check | Fictional inquiry saved and receipt appeared with no browser warnings or errors |

## Skills and evidence

| Skill | Feature | Code or test |
| --- | --- | --- |
| React, TypeScript, responsive CSS, semantic HTML | Public intake, accessible label and focus behavior, edition and metric navigation | [Inquiry form](frontend/src/PublicInquiry.tsx), [staff dashboard](frontend/src/StaffWorkspace.tsx), [styles](frontend/src/styles.css), [browser test](frontend/e2e/sponsorship.spec.ts) |
| FastAPI, Pydantic, API design | Server-side validation and separate partnership, deliverable, reporting, and recap modules | [App](backend/hub/main.py), [input schemas](backend/hub/schemas.py), [workflow tests](backend/tests/test_workflow.py) |
| Authentication and authorization | Expiring, revocable staff sessions, restricted reads and writes | [Session code](backend/hub/auth.py), [staff access test](backend/tests/test_workflow.py) |
| SQLAlchemy, Alembic, SQLite | Foreign keys, integer cents, atomic activity history, repeatable fixtures | [Models](backend/hub/models.py), [migration](backend/alembic/versions/fcc8ec45ffaa_create_sponsorship_workflow_tables.py), [seed](backend/hub/seed.py) |
| Reporting and testing | Timezone-aware overdue metrics with source IDs and a linked commitment list | [Reporting](backend/hub/reporting.py), [timezone and metric tests](backend/tests/test_workflow.py) |
| Applied AI engineering | Versioned prompt, provider adapter, schema parsing, exact claim verification, human approval, template fallback | [Prompt](backend/hub/prompts/recap-v1.txt), [adapter and evaluator](backend/hub/recap_provider.py), [recap service](backend/hub/recaps.py), [failure-case tests](backend/tests/test_workflow.py) |
| CI and end-to-end verification | Public inquiry through persisted recap approval | [Playwright workflow](frontend/e2e/sponsorship.spec.ts), [GitHub Actions](.github/workflows/checks.yml) |

## Résumé bullets

- Built a React and FastAPI sponsorship portal that takes public inquiries through staff triage, sponsorship confirmation, and proof-linked deliverable tracking, with SQLite persistence, audit history, and traceable event metrics.
- Implemented a sponsor recap workflow with a versioned prompt, provider adapter, schema validation, and record-level claim checks, plus human approval and an offline template fallback tested through the browser.

[Copy-ready Grok review brief](docs/grok-review.md)
