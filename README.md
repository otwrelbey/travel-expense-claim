# Travel expense claim

Reusable Alderbridge reimbursement exercise skill. All organizations and records are fictional and confer no real authority.

## Setup

Python 3.11+ with pypdf and openpyxl is required. Install jsonschema for snapshot validation. The source data is not a reusable bundled feed. Every new run must freshly read all five native sources and retain the content actually used.

## Assignment references

- Full Project D task: https://private-pecorino-70e.notion.site/Travel-expense-claim-Task-and-submission-3da0b700541e81249039eff895f77c98
- Repository template: https://github.com/GitRollTraining/travel-expense-claim
- Project D in Work Sim: https://work-sim.catalyte.ai/s/project-d-travel-expense-claim
- Entire setup lesson: https://classroom.google.com/c/ODcyMjA4NTkwNDk2/m/ODc0NzI2NzQzMzQ2/details
## Native sources

- Travel registers: https://docs.google.com/spreadsheets/d/1338nvKD6rgAdLgGRhYCMMlQyDNLK0sE8pvFWrZAaaxg/edit
- Initial claims: https://drive.google.com/file/d/13sRj6s_kMeP1hsYGstWWmfkb6SCN1YOS/view
- Claim updates: https://drive.google.com/file/d/16829RwrGrMCK9oq5TnWuytFewGk_8xQP/view
- Receipts: https://drive.google.com/file/d/1Ynn1VLH-faRIy91xy95rOWwCBhy5mjjM/view
- Policy: https://private-pecorino-70e.notion.site/Project-D-Alderbridge-travel-reimbursement-policy-POL-2026-1-3d80b700541e81ed93ebd386abc1dcb0

## Run and replay

The checked-in baseline uses retained source content and does not assert fresh access. From repository root:

    python artifacts/runs/baseline-20261204042240/scripts/process_claims.py --batch 1
    python artifacts/runs/baseline-20261204042240/scripts/process_claims.py --batch 2
    python artifacts/runs/baseline-20261204042240/scripts/process_claims.py --batch 3
    python artifacts/runs/baseline-20261204042240/scripts/process_claims.py --batch 4
    python artifacts/runs/baseline-20261204042240/scripts/process_claims.py --batch 4 --replay

For a new run, create a new run folder and source manifest after fresh reads, then set a new run ID in a copied processor. Never overwrite a sealed run if source/state changes.

## Outputs and verification

A run contains sources.json, one JSON snapshot per batch, claims.csv, repair-queue.json and report.md. Snapshots use snapshot.schema.json, bind sources.json and predecessor hashes, and keep Finance IDs separate from cancellation IDs.

Validate with a Draft 2020-12 JSON Schema validator. Also verify source and predecessor hashes, event uniqueness, identity/revision links, amounts, state transitions and cancellation references. A passing schema check does not prove source completeness. Record missing source scope and any unrun checks.

## Handoff

Resume from report.md and repair-queue.json. Issues name an owner, reason and evidence/action required. Apply partial responses only to matching subjects/revisions. Finance must resolve post-dispatch changes and adjustments. Preserve historic transfers and do not infer payment from a request.

## Interview rule

You conduct the stakeholder interview yourself, and the questions are yours. Do not connect a coding agent or any other AI to the interview to run, script, or automate it. The interview transcript is assessed together with the code; a project whose interview was run by an agent is not scored.

Original Work Sim exports remain unrewritten under interviews/.
