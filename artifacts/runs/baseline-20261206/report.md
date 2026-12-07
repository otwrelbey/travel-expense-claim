# Project D operations handoff

- Run: baseline-20261206
- Arrival batch: 4
- Source version: SRC-D-3 + POL-2026.2
- Case clock: 2026-11-15 (Europe/Amsterdam)
- Source manifest SHA-256: 7708d56ff6f0122728c6695796c6814429b5fec7412d0a629be1ba6c51a99b96
- Current claims: 121; recorded allowed total: €13,054.16; net confirmed paid total: €12,034.15.

## Claim states

| State | Count |
|---|---:|
| closed-reimbursed | 100 |
| held | 15 |
| pending | 5 |
| rejected | 1 |

The allowed total includes only lines with known calculations; unknown lines remain blank in claims.csv. A Finance request is a proposal, and accepted, failed, or cancelled requests do not establish a transfer.

## Material batch changes

- C09: revision/status/amount/payment changed from r2 pending to r2 closed-reimbursed (allowed 8000→8000 cents; paid 0→8000 cents).
- C12: revision/status/amount/payment changed from r2 pending to r2 closed-reimbursed (allowed 7000→7000 cents; paid 0→7000 cents).
- C17: revision/status/amount/payment changed from r1 pending to r1 closed-reimbursed (allowed 10000→10000 cents; paid 0→10000 cents).
- C18: revision/status/amount/payment changed from r2 held to r2 held (allowed 10000→10000 cents; paid 0→10000 cents).
- C19: revision/status/amount/payment changed from r2 held to r3 closed-reimbursed (allowed None→8000 cents; paid 10000→8000 cents).
- C20: revision/status/amount/payment changed from r1 held to r1 closed-reimbursed (allowed 10000→10000 cents; paid 10000→10000 cents).
- C24: revision/status/amount/payment changed from r1 pending to r1 closed-reimbursed (allowed 5000→5000 cents; paid 0→5000 cents).
- C121: revision/status/amount/payment changed from r2 pending to r2 closed-reimbursed (allowed 2000→2000 cents; paid 0→2000 cents).

Predecessor: batches/3.json (hash-bound by the snapshot).

## Travel cancellations

Processes: 4; states: confirmed=4.

| Process | Target | Trip / revision | Permit / revision | State | Financial state | Affected claims |
|---|---|---|---|---|---|---|
| TC018 | trip | T18 / 1 | — | confirmed | unresolved | C18 |
| TC019 | trip | T19 / 1 | — | confirmed | resolved | C19 |
| TC121 | permit | T121 / 1 | P121 / 1 | confirmed | resolved | C121 |
| TC122 | trip | T122 / 1 | P122 / 1 | confirmed | no-financial-effect | none |

No-claim cancellation processes: TC122. No claim rows were invented.

## Financial and operational work remaining

- **ISS-decision-pending-C08-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C08 revision 1.
- **ISS-decision-pending-C08-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C08 revision 1.
- **ISS-decision-pending-C08-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C08 revision 1.
- **ISS-decision-pending-C10-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C10 revision 1.
- **ISS-decision-pending-C10-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C10 revision 1.
- **ISS-decision-pending-C10-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C10 revision 1.
- **ISS-decision-pending-C112-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C112 revision 1.
- **ISS-decision-pending-C112-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C112 revision 1.
- **ISS-decision-pending-C112-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C112 revision 1.
- **ISS-decision-pending-C113-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C113 revision 1.
- **ISS-decision-pending-C113-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C113 revision 1.
- **ISS-decision-pending-C113-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C113 revision 1.
- **ISS-decision-pending-C114-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C114 revision 1.
- **ISS-decision-pending-C114-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C114 revision 1.
- **ISS-decision-pending-C114-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C114 revision 1.
- **ISS-decision-pending-C116-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C116 revision 1.
- **ISS-decision-pending-C116-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C116 revision 1.
- **ISS-decision-pending-C116-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C116 revision 1.
- **ISS-decision-pending-C117-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C117 revision 1.
- **ISS-decision-pending-C117-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C117 revision 1.
- **ISS-decision-pending-C117-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C117 revision 1.
- **ISS-decision-pending-C118-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C118 revision 1.
- **ISS-decision-pending-C118-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C118 revision 1.
- **ISS-decision-pending-C118-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C118 revision 1.
- **ISS-decision-pending-C119-r1-director** — Required director review response is missing for this claim revision. Owner: DIR-01. Next: Receive the director decision for C119 revision 1.
- **ISS-decision-pending-C13-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C13 revision 1.
- **ISS-decision-pending-C13-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C13 revision 1.
- **ISS-decision-pending-C13-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C13 revision 1.
- **ISS-decision-pending-C14-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C14 revision 1.
- **ISS-decision-pending-C15-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C15 revision 1.
- **ISS-decision-pending-C15-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C15 revision 1.
- **ISS-decision-pending-C15-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C15 revision 1.
- **ISS-decision-pending-C18-r2-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C18 revision 2.
- **ISS-decision-pending-C18-r2-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C18 revision 2.
- **ISS-decision-pending-C18-r2-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C18 revision 2.
- **ISS-decision-pending-C21-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C21 revision 1.
- **ISS-decision-pending-C22-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C22 revision 1.
- **ISS-decision-pending-C22-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C22 revision 1.
- **ISS-decision-pending-C22-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C22 revision 1.
- **ISS-decision-pending-C23-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C23 revision 1.
- **ISS-decision-pending-C23-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C23 revision 1.
- **ISS-decision-pending-C23-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C23 revision 1.
- **ISS-decision-pending-C25-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C25 revision 1.
- **ISS-decision-pending-C25-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C25 revision 1.
- **ISS-decision-pending-C25-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C25 revision 1.
- **ISS-decision-pending-C26-r1-administration** — Required administration review response is missing for this claim revision. Owner: ADMIN-01. Next: Receive the administration decision for C26 revision 1.
- **ISS-decision-pending-C26-r1-budget_owner** — Required budget_owner review response is missing for this claim revision. Owner: LEAD-01. Next: Receive the budget_owner decision for C26 revision 1.
- **ISS-decision-pending-C26-r1-supervisor** — Required supervisor review response is missing for this claim revision. Owner: SUP-01. Next: Receive the supervisor decision for C26 revision 1.
- **ISS-finance-resolution-required-C18-r2** — A material change or post-payment adjustment occurred after Finance accepted/cancelled the request; current Finance resolution is missing. Owner: FIN-01. Next: Finance supplies an explicit resolution for the exact current obligation and preserves the original transfers.
- **ISS-line-C03-r1-COST-03-1** — Cost ID also appears in another claim but is not linked as an earlier claim. Owner: EMP-01. Next: Resolve COST-03 on C03 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C08-r1-COST-08-1** — Merchant payment evidence is missing or duplicated. Owner: EMP-01. Next: Resolve COST-08 on C08 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C08-r1-COST-08-2** — Employee payment date is unavailable for cap and FX selection. Owner: EMP-01. Next: Resolve COST-08 on C08 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C10-r1-COST-10-1** — International trip has late_permit; a reimbursement waiver is not supplied for this cost. Owner: EMP-01. Next: Resolve COST-10 on C10 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C110-r1-COST-110-1-1** — Exact payment-date FX rate is missing or ambiguous. Owner: EMP-03. Next: Resolve COST-110-1 on C110 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C111-r1-COST-111-1-1** — Exact payment-date FX rate is missing or ambiguous. Owner: EMP-03. Next: Resolve COST-111-1 on C111 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C112-r1-COST-112-1-1** — Exact payment-date FX rate is missing or ambiguous. Owner: EMP-03. Next: Resolve COST-112-1 on C112 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C112-r1-COST-112-1-2** — Late filing after 2026-09-01 has no matching Finance exception. Owner: EMP-03. Next: Resolve COST-112-1 on C112 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C113-r1-COST-113-1-1** — Exact payment-date FX rate is missing or ambiguous. Owner: EMP-03. Next: Resolve COST-113-1 on C113 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C114-r1-COST-114-2-1** — Merchant payment evidence is missing or duplicated. Owner: EMP-03. Next: Resolve COST-114-2 on C114 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C114-r1-COST-114-2-2** — Employee payment date is unavailable for cap and FX selection. Owner: EMP-03. Next: Resolve COST-114-2 on C114 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C116-r1-COST-116-1-1** — Applicable lodging/meals cap is missing or ambiguous for destination, currency, and payment date. Owner: EMP-03. Next: Resolve COST-116-1 on C116 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C116-r1-COST-116-2-1** — Exact payment-date FX rate is missing or ambiguous. Owner: EMP-03. Next: Resolve COST-116-2 on C116 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C117-r1-COST-117-1-1** — Unknown expense category 'entertainment'. Owner: EMP-03. Next: Resolve COST-117-1 on C117 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C117-r1-COST-117-1-2** — Expense category has no defined cap rule. Owner: EMP-03. Next: Resolve COST-117-1 on C117 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C22-r1-COST-22-1** — Exact payment-date FX rate is missing or ambiguous. Owner: EMP-01. Next: Resolve COST-22 on C22 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C23-r1-COST-23-1** — Applicable lodging/meals cap is missing or ambiguous for destination, currency, and payment date. Owner: EMP-01. Next: Resolve COST-23 on C23 revision 1 with matching source evidence or authorized Finance input.
- **ISS-line-C25-r1-COST-25-1** — International trip has permit_unapproved; a reimbursement waiver is not supplied for this cost. Owner: EMP-01. Next: Resolve COST-25 on C25 revision 1 with matching source evidence or authorized Finance input.
- **ISS-return-D-C21-1-claim-budget_owner-1** — Obtain funding decision. Owner: ADMIN-01. Next: Obtain the requested evidence or decision, record its repair owner, then submit a new subject revision for review.
- **ISS-return-owner-missing-D-C09-1-claim-budget_owner-1** — The return record does not name a repair owner, although the interview requires one. Owner: ADMIN-01. Next: Operations obtain and record the named repair owner; do not infer who performed the repair.
- **ISS-return-owner-missing-D-C21-1-claim-budget_owner-1** — The return record does not name a repair owner, although the interview requires one. Owner: ADMIN-01. Next: Operations obtain and record the named repair owner; do not infer who performed the repair.

Open repair queue: repair-queue.json (70 open items; 137 recorded queue changes).

### Finance request states

- REQ-C03 (C03 r1): held, €200.00; Finance events: F-C03-accepted, F-C03-1.
- REQ-C110 (C110 r1): held, €25.00; Finance events: F-C110-accepted, F-C110-1.
- REQ-C111 (C111 r1): held, €25.00; Finance events: F-C111-accepted, F-C111-1.
- REQ-C119 (C119 r1): proposed, €1,000.01; Finance events: none.
- REQ-C13 (C13 r1): proposed, €50.00; Finance events: none.
- REQ-C18 (C18 r2): held, €100.00; Finance events: F-C18-accepted, F-C18-1, F-C18-2, F-C18-3.
- REQ-C19 (C19 r3): accepted, €80.00; Finance events: F-C19-accepted, F-C19-1, F-C19-2, F-C19-3, F-C19-4.
- REQ-C20 (C20 r1): accepted, €100.00; Finance events: F-C20-accepted, F-C20-1, F-C20-2, F-C20-3.
- REQ-C26 (C26 r1): proposed, €100.00; Finance events: none.

## Deliverables and source scope

- Current claim table: claims.csv
- Current snapshot: batches/4.json
- Repair queue: repair-queue.json
- Source reads: all five native locations are bound in sources.json; retained pages/tabs and hashes are recorded there.
- Snapshots retain only Finance IDs in admitted_event_ids; cancellation IDs remain in travel_cancellations.

## Limits

This is a deterministic local exercise processor. Reviewer judgment, exception authority, travel booking, communication, and money movement remain human-owned. Rejected imports and open issues are not treated as approvals. The source-data exceptions and known package gaps are visible above.
