# Heirs of Afrika Partnership Hub | Impact brief

**Status** · Portfolio prototype with a completed synthetic benchmark. A company pilot would establish staff time saved, recap adoption, and sponsor outcomes.

## Project summary

> I built a sponsorship operations hub designed for Heirs of Afrika’s International Women of Power workflow. It turns completed sponsor commitments and proof links into reviewable post-event recaps. In a local benchmark with 24 fictional sponsors, the Hub generated a draft for every sponsor, matched all 144 proof links to their source records, and flagged 48 unfinished commitments for follow-up. All 24 mocked provider timeouts produced usable template drafts. The business opportunity is to reduce the time staff spend reconstructing what each sponsor received and give them a clear record of what still needs attention. A proposed pilot would measure active minutes per approved recap, proof completeness, and on-time recap delivery.

## What the benchmark proved

| Measure | Observed result |
| --- | --- |
| Draft automation | 24 of 24 fictional sponsor cases generated a draft using the simulated provider. |
| Evidence matching | 144 of 144 expected deliverable IDs and proof URLs matched. The app checked the stored source mappings. |
| Follow-up visibility | All 48 incomplete commitments appeared in evidence gaps. All 24 canceled commitments stayed out of the recaps. |
| Approval persistence | All 24 test approvals persisted in SQLite. The harness submitted approvals through the staff API. |
| Provider failure | All 24 injected timeouts produced a labeled plain template with matching source records. |
| Local processing | Median draft request time was 3.06 ms. The 95th percentile was 9.37 ms. These are in-process API measurements using a simulated model and local SQLite. |

The benchmark ran against commit `e508e69` with a disposable database and three case sizes. Timing covers draft generation and persistence. Staff review, browser and network overhead, and live model latency require separate measurement. The fixture URLs were checked for exact matches to stored records. An authorized staff reviewer still needs to verify the underlying evidence in a real pilot.

[Benchmark output](../benchmarks/results.json) · [Reproducible harness](../benchmarks/benchmark_recaps.py)

## Pilot for the International Women of Power team

**Pilot decision** · Use the Hub on one event edition if it reduces reporting effort while preserving the quality of sponsor evidence. Start with 6–10 representative recap cases using company-approved records and an authorized reviewer. Include simple and complex sponsorships, plus a case with outstanding proof. Count only a recap that passes the same approval criteria in both workflows.

| Measure | How to collect it | Suggested pilot target |
| --- | --- | --- |
| Active staff minutes per approved recap | Time the same reporting work with the current tracker and with the Hub. Include finding proof, drafting, editing, and final approval. Capture intake or tracking work separately so displaced effort stays visible. Swap which workflow goes first across matched cases. | At least 30% less total active reporting time across matched cases. |
| Drafts used | Divide Hub-generated drafts used as the basis for approved recaps by eligible pilot recaps. Record why staff start over or skip a draft. | Use the Hub draft for at least 80% of eligible pilot recaps. |
| Proof completeness | Divide proof-verified claims by all delivery claims in approved recaps. A human opens each proof link and checks it supports the claim. Track outstanding obligations separately. | Every approved delivery claim has verified proof. |
| On-time recap coverage | Divide recaps sent by their agreed due date by all recaps due. Record sending manually. | Establish a baseline, then compare across editions. |
| Ownership and follow-up | Review open deals weekly for an owner, next action, follow-up date, and overdue status. | Establish a baseline and track the share with a documented next step. |

### Collection sheet

| Case ID | Workflow first | Manual active min | Hub active min | Evidence gaps | Hub draft used? | Claims verified / total | Approval date | Due date | Date sent | Notes |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |
| Pilot-01 |  |  |  |  |  |  |  |  |  |  |
| Pilot-02 |  |  |  |  |  |  |  |  |  |  |

**Report the pilot result** · Sum manual minutes and Hub minutes over the same completed cases. Divide the difference by total manual minutes for percentage reduction. Divide minutes saved by 60 for staff-hours saved. Report the sample size, the date range, and any cases excluded or still outstanding. Keep notes on missing evidence and manual draft rework.

**Planning example** · If manual recap prep takes 20 active minutes and the Hub workflow takes eight, the difference is 12 minutes per recap, or 60%. At 24 recaps, that would free 4.8 staff-hours in a reporting cycle. Replace both timing inputs with pilot measurements before citing this as a result.

### A short pitch to the team

> I built a local demo to help the partnerships team go from sponsor inquiry to an evidence-backed recap. The pilot would start with one edition and compare your current tracker workflow with the Hub on a small set of sponsor reports. We’d measure time from pulling proof through approving each recap, check every claim against its source, and track what still needs follow-up. The first pilot can use the plain template so the team can evaluate the workflow independently of model availability.

### Reproduce the benchmark

Run from the repository root after [setting up the project virtual environment](../README.md#run-locally). The harness seeds its own disposable database. Expect the same counts. Local request timing can vary.

```bash
.venv/bin/python benchmarks/benchmark_recaps.py
```
