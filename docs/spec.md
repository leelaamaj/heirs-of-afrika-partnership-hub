# Partnership Hub specification

## Intended users and workflow

Prospective sponsors submit an inquiry for an open event edition and receive a receipt on screen. Staff sign in to assign owners and follow-up dates, record proposals and agreed amounts, and manage proofs for commitments. Event leads use the dashboard to inspect source records. Staff generate, review, edit, and approve a sponsor recap.

The HTML demo informed the public intake and follow-up flow. The tracker informed the pipeline stages, edition, monetary, and commitment fields. Demo data is fictional and seeded locally.

## Data and API

An event edition owns partnerships. A partnership records the sponsor organization, contact, interest, pipeline stage, owner, follow-up, and proposed and agreed USD cents. Deliverables reference a partnership and optionally a staff owner. Activity entries reference a partnership and an optional actor. Recap drafts and approved revisions retain their source, prompt version, supporting records, gaps, author, and approval metadata. Staff sessions reference active staff accounts and expire.

| Surface | Routes |
| --- | --- |
| Public | `GET /api/public/events`, `POST /api/inquiries` |
| Staff session | `POST /api/auth/login`, `GET /api/auth/session`, `POST /api/auth/logout` |
| Edition and pipeline | `GET /api/events`, `GET /api/staff`, `GET /api/partnerships?event_id=…`, `GET/PATCH /api/partnerships/{id}`, `GET /api/partnerships/{id}/activity` |
| Commitments | `GET/POST /api/partnerships/{id}/deliverables`, `PATCH /api/deliverables/{id}` |
| Dashboard | `GET /api/events/{id}/dashboard` |
| Recaps | `GET/POST /api/partnerships/{id}/recaps`, `PATCH /api/recaps/{id}`, `POST /api/recaps/{id}/approve` |

## EARS requirements

| ID | Requirement |
| --- | --- |
| R1 | When a prospect submits a valid inquiry for an active edition, the system shall store it in New and confirm receipt. If validation fails, the system shall return errors and create no record. |
| R2 | If the request lacks an active staff session, the system shall deny private reads and writes. When staff change a pipeline field or deliverable, the system shall save the material changes, timestamp, and actor in the same transaction. |
| R3 | When staff confirm a sponsorship, the system shall require agreed USD cents. When staff mark a deliverable Delivered, the API shall require a valid HTTP(S) proof URL. |
| R4 | When staff view an edition dashboard, the system shall calculate open inquiries, overdue follow-ups as of the edition’s date, confirmed cents, and delivered commitments out of uncanceled commitments, with traceable source rows. |
| R5 | When generating a sponsor recap, the system shall provide only delivered commitments with proof to the provider and validate claims against those inputs. The recap shall expose supporting records and evidence gaps to staff. |
| R6 | If the model fails or its output fails validation, the system shall generate a labeled plain template. The interface shall label simulated output. When staff approve a saved revision with current evidence, the system shall persist it with the evidence snapshot, approval time, and approver. |
| R7 | When a person uses the public or staff interface by keyboard or on a narrow screen, the system shall expose labeled controls, visible focus, and meaningful loading, empty, error, and success states. |
