# Grok review brief

Review this portfolio repository snapshot for correctness, edge cases, security, and missing tests. Use file and line references and state how to reproduce each finding. The code and fixtures represent a local demo with fictional data.

The workflow runs from public inquiry to staff sign-in, ownership and follow-up, deal confirmation, proof-gated delivery, dashboard inspection, and recap editing and approval.

- Trace public validation and staff session checks through `backend/hub/schemas.py`, `backend/hub/auth.py`, and the feature routes.
- Inspect database constraints, concurrent edits, and transactional activity in `backend/hub/models.py`, `backend/hub/records.py`, and the Alembic revision.
- Verify overdue boundaries and dashboard record mappings in `backend/hub/reporting.py` and `frontend/src/StaffWorkspace.tsx`.
- Review the prompt, adapter, claim evaluator, evidence snapshots, approval guard, and fallback in `backend/hub/recap_provider.py` and `backend/hub/recaps.py`. Look for unsupported claims, stale evidence, provider failures, and subtle handling of human edits.
- Check keyboard focus, labels, responsive layout, and async feedback in `frontend/src/`. Compare test coverage against `docs/spec.md`.

Use the verification commands and results in the README. The browser run uses a simulated provider. The HTTP adapter is covered with mocked transport responses.
