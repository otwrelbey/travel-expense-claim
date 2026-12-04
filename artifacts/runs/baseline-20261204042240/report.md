# Travel reimbursement operations handoff

- Run: baseline-20261204042240; case clock 2026-11-15 Europe/Amsterdam; source versions SRC-D-3 and POL-2026.2.
- Complete retained source materials and hashes are in sources.json; sealed arrival states are in batches/.
- Factual status and handoff only. Human approval, exception, booking and payment authority remain with named roles.

## Current state

- 121 claims; closed-reimbursed: 3, held: 11, pending: 7, ready: 98, rejected: 1, withdrawn: 1.
- 9 Finance event IDs; 9 independent cancellation processes; 11 open repair items.

## Unresolved work

- C08:COST-08: receipt or merchant proof missing Owner: EMP-01. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C110:COST-110-1: payment-date exchange rate missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C111:COST-111-1: payment-date exchange rate missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C112:COST-112-1: payment-date exchange rate missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C113:COST-113-1: payment-date exchange rate missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C114:COST-114-2: receipt or merchant proof missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C116:COST-116-1: applicable cap missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C116:COST-116-2: payment-date exchange rate missing Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C117:COST-117-1: category undefined Owner: EMP-03. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C22:COST-22: payment-date exchange rate missing Owner: EMP-01. Next: Supply corrected evidence or source definition, then reprocess this revision.
- C23:COST-23: applicable cap missing Owner: EMP-01. Next: Supply corrected evidence or source definition, then reprocess this revision.

## Replay

Each batch binds its predecessor by SHA-256. Replay uses retained inputs and does not claim fresh access. See the skill and README for fresh-read requirements and resume instructions.
## Source-grounded implementation choices

- Independent work: policy POL-2026.2 allows independent claims to continue while affected work is held. The processor works claim by claim and assigns line-level issues; see C09 revision 2 in the update binder and the batch 3 snapshot.
- Revalidation: policy POL-2026.2 invalidates dependent review on material fact changes. Claim updates C09 revision 2 and C19 revisions 2–3 remain separate revisions; the processor selects the current revision and exact-revision decisions.
- Financial completion: the policy requires matching current decisions, obligation and net paid with all required resolutions. Finance event F-C01-1 is a settled event in batch 2; a request alone is not treated as payment.
- Repair queue: issues are grouped by record/expense and identify owner and evidence/action; partial updates do not alter unrelated records. The queue is retained in repair-queue.json.

## Verification limitations

The retained source and predecessor hashes and required snapshot field shapes were checked. The dedicated JSON Schema validator is not installed. The current processor also does not yet fully validate deadline exceptions, permit approval timing, budget ledger sufficiency, every Finance event payload and resolution, or cancellation authority and event ordering. Therefore these generated states are a partial implementation result and must not be treated as a completed financial or approval determination. The original task still requires those branches to be implemented and verified before submission.