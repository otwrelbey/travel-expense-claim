# Implementation contract

The repository processor is a local exercise tool, not an accounting system. It reads the retained exports under artifacts/runs/<run-id>/sources and sources.json, then rebuilds the state through the selected arrival batch.

The four implementation choices recorded for baseline-20261206 are:

1. Hold only affected claims or processes, and continue independent work. This follows POL-2026.2 and applies to the batch 1 returns for C09 and C21 while TC122 remains an independent no-claim trip process.
2. Revalidate dependent facts and approvals after material changes while preserving history. C09 revision 2 changes the trip from T09 to T09B; C19 revision 3 follows confirmed cancellation TC019.
3. Require current decisions, the current obligation, net confirmed transfers, any required Finance resolution, and zero open issues before reimbursed closure. For C19, inspect F-C19-1 (€100 settlement), F-C19-3 (€20 refund), F-C19-4 (€80 Finance resolution), and the €80 revision 3 exception before closing at batch 4.
4. Key repairs to a subject/revision and affected field or line, preserving evidence, owner, and next action. A partial response resolves only its matching item. C09's revised trip evidence and C21's funding decision remain independent repair paths.

The initial source read found a stale repository README that named a baseline run not present in the worktree, and a policy URL slug ending in POL-2026-1 while the live page and review packets identify POL-2026.2. The retained source bytes and observed page version govern; update stale documentation to match actual files. The two return records do not name repair owners even though the interview says returns need a named owner. Keep those cases held and assign only the operations follow-up to obtain a named repair owner.

## Workflow improvements

- Preflight the source manifest, retained hashes, all ten workbook tabs, declared PDF page coverage, and case clock before sealing a batch. This catches incomplete or mismatched bundles earlier; it cannot establish that a live source was freshly read, which remains an operator responsibility.
- Run batches through one sequential wrapper that resumes only a contiguous sealed prefix, stops on failure, and verifies the final handoff. This removes repeated command entry without changing the rule that no sealed snapshot is rewritten.
- Report only fields that changed from the predecessor. C18 stays held while its net paid amount changes; C19 changes revision, status, allowed amount, and net paid. Group issue counts by owner for triage while retaining each issue record and its specific next action.
- Keep regression checks on the observed edge cases: C17's failed event before its later settlement; C19's settlement, refund, and resolution; C24's excluded related cost; C121's permit-only cancellation; TC122's no-claim duplicate; and C09/C21's separate returns and missing repair-owner data.
- Check Entire capture around commits. The processor commit initially had no checkpoint because the Codex session was not tracked. Use the supported attach preview for missed sessions and require approval before applying any rewrite or transcript upload.

The original baseline snapshots and their report remain sealed. The clearer report rendering applies to new runs; the regression check exercises the revised rendering against the retained predecessor/current snapshots without rewriting baseline outputs.
