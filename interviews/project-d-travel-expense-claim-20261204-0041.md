# Project D — Travel Expense Claim Interview

Participant: Shae · Exported: 12/3/2026, 7:41:32 PM

## Travel Administration Lead · Travel Administration Lead

**Shae** · Voice · 07:24 PM

Hi, my name is Shay and I thank you for taking the time to meet with me. I am the automation specialist and I will be creating the skill to help with the travel claims. Could you take me through some of your workflow and your pain points?

**Travel Administration Lead** · Voice · 07:24 PM

I coordinate travel reimbursements at Alderbridge. Much of my time goes into checking evidence, chasing reviews, and finding out what Finance actually paid, especially when a claim changes. I receive employee claims, verify the arithmetic, coordinate the required approvals from budget owners, supervisors, and sometimes directors, and then prepare the request for Finance to pay. A major pain point is chasing missing receipt details and handling corrections that come in after a request has been dispatched. Which part of this do you want to explore first?

**Shae** · Voice · 07:24 PM

How do you handle those corrections when they come in after a request has been dispatched?

**Travel Administration Lead** · Voice · 07:24 PM

When a correction arrives after a request is dispatched, I must first contact Finance to verify the status or request cancellation. I hold any replacement claim until Finance confirms the outcome. If money was already paid, they decide on any necessary adjustments, and I preserve the original transfers while reconciling the balance with the new facts.

**Shae** · Voice · 07:25 PM

Okay, could you also provide me with all of the sources that I'm going to need to use?

**Travel Administration Lead** · Voice · 07:25 PM

I cannot provide the entire source inventory at once. We share relevant sources as you ask about specific business questions or parts of the workflow. Which part of the process would you like to investigate next?

**Shae** · Voice · 07:25 PM

Could you take me through the budget process, please?

**Travel Administration Lead** · Voice · 07:25 PM

The budget owner reviews claims using a central ledger that shows total allocation, net settled expenditures, and remaining commitments. The budget owner must approve funding to cover the requested obligation once before the request can proceed to Finance. You can find these records in the Travel registers workbook.

- [Travel registers](https://docs.google.com/spreadsheets/d/1338nvKD6rgAdLgGRhYCMMlQyDNLK0sE8pvFWrZAaaxg/edit)

**Shae** · Voice · 07:25 PM

Thank you so much. And in terms of any other sources related to the financial side, are there any I should be aware of?

**Travel Administration Lead** · Voice · 07:25 PM

Yes, for the financial side, you should also be aware of the Finance activity tab and the Exchange Rates tab in the Travel registers workbook. These track actual payments, pending or failed outcomes, and exact currency conversion rates for each payment date.

- [Travel registers](https://docs.google.com/spreadsheets/d/1338nvKD6rgAdLgGRhYCMMlQyDNLK0sE8pvFWrZAaaxg/edit)

**Shae** · Voice · 07:26 PM

What about for operations? Are there any specific sources that I need for operations?

**Travel Administration Lead** · Voice · 07:26 PM

For operations, you will need the Initial Claim binder and the Claim Updates binder for submissions and corrections. Receipts are found in the Receipt binder, and travel cancellations are tracked in their own tab in the Travel registers workbook.

- [Initial claim binder](https://drive.google.com/file/d/13sRj6s_kMeP1hsYGstWWmfkb6SCN1YOS/view)
- [Claim updates binder](https://drive.google.com/file/d/16829RwrGrMCK9oq5TnWuytFewGk_8xQP/view)
- [Receipt binder](https://drive.google.com/file/d/1Ynn1VLH-faRIy91xy95rOWwCBhy5mjjM/view)
- [Travel registers](https://docs.google.com/spreadsheets/d/1338nvKD6rgAdLgGRhYCMMlQyDNLK0sE8pvFWrZAaaxg/edit)

**Shae** · Voice · 07:26 PM

Thank you so much. In terms of the review process or the SOPs that I need to be aware of, is there a source for that?

**Travel Administration Lead** · Voice · 07:26 PM

The review process and general reimbursement rules are outlined in the Travel reimbursement policy. You can find those details on the policy page.

- [Travel reimbursement policy](https://private-pecorino-70e.notion.site/Project-D-Alderbridge-travel-reimbursement-policy-POL-2026-1-3d80b700541e81ed93ebd386abc1dcb0)

**Shae** · Voice · 07:27 PM

In terms of human approval for this, who has decision ownership and what are those roles?

**Travel Administration Lead** · Voice · 07:27 PM

Decision ownership involves several specific roles: administration checks for completeness and eligibility; the budget owner controls funding based on the ledger; the supervisor reviews the travel's purpose and consistency; and a director provides additional authorization for costs over one thousand Euros. Is there a specific role you want to examine further?

**Shae** · Voice · 07:27 PM

Yes, the role of the supervisor as well as the travel purposes.

**Travel Administration Lead** · Voice · 07:27 PM

The supervisor verifies that the trip aligns with business purposes, confirms the client commitment, ensures schedule coverage, and checks that the costs are consistent with the original approved permit.

**Shae** · Voice · 07:27 PM

Okay, and what about the director in the additional authorizations?

**Travel Administration Lead** · Voice · 07:27 PM

The director provides additional authorization when the reviewed claim's entitlement or the international permit estimate exceeds one thousand Euros. This check applies independently to both the permit estimate and the final claim value.

**Shae** · Voice · 07:28 PM

Any more information I should know about the budget owner? Or what is needed specifically for this skill automation?

**Travel Administration Lead** · Voice · 07:28 PM

The budget owner checks the claim against the complete department ledger, comparing the allocation against net spent money and remaining commitments. For your automation, you need to capture the budget owner's decision, any reason provided, and ensure the response correctly references the claim's subject and version.

**Shae** · Voice · 07:28 PM

Okay, thank you. In terms of decision types, approvals, rejections, partial approvals, and any others that need to be recognized, could you tell me more about those?

**Travel Administration Lead** · Voice · 07:28 PM

You need to recognize three main types of decisions: approvals, rejections, and returns. An approval allows the process to continue, a rejection stops it with a reason, and a return specifies concrete repairs with a named owner who must fix the issue before the review resumes.

**Shae** · Voice · 07:29 PM

What information must be available before a decision can be recorded?

**Travel Administration Lead** · Voice · 07:29 PM

To record a decision, you must have the specific subject type and version, the stable actor providing the outcome, the assigned roles, the outcome itself, and any reasoning or repair details, along with the source versions being evaluated.

**Shae** · Voice · 07:29 PM

What is required reasons, supporting evidence, timestamps, or decision identifiers?

**Travel Administration Lead** · Voice · 07:29 PM

A decision packet requires the unique decision identifier, the exact subject type and revision, the actor's stable identifier and assigned roles, the outcome and reason, any repair fields, the specific source versions considered, and the UTC business time of the reply.

**Shae** · Voice · 07:30 PM

How do decisions connect to specific claims, expense lines, trips, or permissions?

**Travel Administration Lead** · Voice · 07:30 PM

Decisions are linked to specific subjects by referencing the exact identifier and revision number for each claim, trip, or permit. This ensures the review applies only to the current facts considered by the reviewer.

**Shae** · Voice · 07:31 PM

How are they amended or suspended or withdrawn?

**Travel Administration Lead** · Voice · 07:31 PM

Amendments are handled by submitting a new claim version, which updates the records while preserving the historical versions for audit. Withdrawals are recorded explicitly, meaning the claim's status changes to withdrawn, but the history is not deleted.

**Shae** · Voice · 07:31 PM

Are there any exceptions and if so who authorizes them?

**Travel Administration Lead** · Voice · 07:31 PM

Finance is the authority for authorizing exceptions regarding reimbursement eligibility, such as for late filings or changes made to claims after dispatch.

**Shae** · Voice · 07:32 PM

Also, in terms of the skill, which activities is the skill able to perform and automate, and what requires human intervention?

**Travel Administration Lead** · Voice · 07:32 PM

The skill can automate tracking receipt details, verifying arithmetic, assembling approval packets, and preparing Finance requests. Human intervention is required for discretionary decisions by budget owners, supervisors, and directors, and for Finance to authorize exceptions for late filings or changes.

**Shae** · Voice · 07:32 PM

Okay.

**Travel Administration Lead** · Voice · 07:32 PM

Is there any specific part of this collaborative process you would like to explore further?

**Shae** · Voice · 07:32 PM

In terms of travel authorizations and permissions. When is travel permission required?

**Travel Administration Lead** · Voice · 07:32 PM

Travel permission is required for every international trip, regardless of the estimated cost, and it must be obtained before any payment or arrangement is made. Domestic travel is exempt from the permit requirement.

**Shae** · Voice · 07:32 PM

Okay.

**Travel Administration Lead** · Voice · 07:32 PM

Do you want to explore

**Shae** · Voice · 07:33 PM

Um, I'm sorry, go ahead.

**Travel Administration Lead** · Voice · 07:33 PM

Do you want to explore the permit review process in more detail?

**Shae** · Voice · 07:33 PM

Yes, please.

**Travel Administration Lead** · Voice · 07:33 PM

For an international permit, I first check the application for administrative completeness. Then, I obtain approval from the budget owner and the supervisor. If the estimated cost is strictly above one thousand Euros, a director must also review it. All required approvals must occur before any arrangements are made.

**Shae** · Voice · 07:33 PM

Is there any source documentation I need for that?

**Travel Administration Lead** · Voice · 07:33 PM

The permit records are maintained in the Trips tab of the Travel registers workbook, while the specific approvals are recorded in the Review ledger and Review packets.

- [Travel registers](https://docs.google.com/spreadsheets/d/1338nvKD6rgAdLgGRhYCMMlQyDNLK0sE8pvFWrZAaaxg/edit)

**Shae** · Voice · 07:34 PM

In terms of the authorization records, are there any required identifiers, dates, destinations, travelers, or approval information needed?

**Travel Administration Lead** · Voice · 07:34 PM

Each authorization record must include the employee and trip identity, the destination and dates, the business purpose and client, the estimated cost, the permit identifier, the budget ledger used, and the specific decisions from named reviewers including their outcomes and reasons.

**Shae** · Voice · 07:34 PM

Okay, are

**Travel Administration Lead** · Voice · 07:34 PM

I'm ready for your next question whenever you are.

**Shae** · Voice · 07:34 PM

Are there any specific recognized permission statuses and what are their meanings?

**Travel Administration Lead** · Voice · 07:34 PM

The recognized statuses are requested, which means the permission has been initiated but not yet confirmed; confirmed, which means the supervisor has approved the action; and retired, used after a valid cancellation to indicate the permission is no longer active.

**Shae** · Voice · 07:34 PM

Okay, so how are travel permissions and trips handled when there's no expense?

**Travel Administration Lead** · Voice · 07:34 PM

If a trip incurs no costs, obligations, or reimbursement requests, it is treated as a no-financial-effect process. It can be closed after the supervisor confirms the cancellation without requiring any claim version.

**Shae** · Voice · 07:35 PM

How are previous decisions and reservations preserved?

**Travel Administration Lead** · Voice · 07:35 PM

Previous decisions and Finance obligations are always kept in the historical record for audit purposes, even when a case is updated or cancelled. They are never deleted or overwritten, ensuring full transparency of the process.

**Shae** · Voice · 07:35 PM

Okay, in terms of your sources, what is the required treatment of the dates, times, currencies, monetary precision, and numerical values?

**Travel Administration Lead** · Voice · 07:35 PM

Source dates are local calendar dates, while event times are in UTC. Monetary amounts in the registers show exact decimals, including cents, and all currency conversions use the exchange rate from the employee-payment date.

**Shae** · Voice · 07:36 PM

Okay, so for the field definitions, what are the business meanings of the fields, codes, statuses, abbreviations, and identifiers?

**Travel Administration Lead** · Voice · 07:36 PM

Fields and codes in our sources reflect specific operational facts, such as claim versions, expense categories, financial amounts, review outcomes, and Finance event details. Identifiers like employee, trip, cost, and decision IDs are case-sensitive and remain immutable across different versions and revisions.

**Shae** · Voice · 07:36 PM

Are there any limitations when it comes to the sources, like incomplete records, inaccessible sections, incompatible formats, or data quality issues?

**Travel Administration Lead** · Voice · 07:36 PM

We address unresolved facts honestly, including missing, stale, or conflicting evidence. Missing values or unavailable caps are not assumed to be zero or safe; they remain unresolved until the required evidence or definition is provided.

**Shae** · Voice · 07:36 PM

How does the information in one source connect to another?

**Travel Administration Lead** · Voice · 07:36 PM

Information across sources is linked using common identifiers such as employee, trip, and cost IDs. This allows me to trace each expense from receipt through review, approval, and final Finance payment.

**Shae** · Voice · 07:37 PM

Which source governs particular business facts when information conflicts?

**Travel Administration Lead** · Voice · 07:37 PM

Finance owns monetary and approval authority, the policy document dictates the rules, and Travel Operations maintains the trip records. When information conflicts, we reconcile those facts with the respective owners instead of assuming one source overrides the other.

**Shae** · Voice · 07:37 PM

In terms of the document organization, what is the structure of the spreadsheets, the tabs, the sections, tables, and relevant locations?

**Travel Administration Lead** · Voice · 07:37 PM

The Travel registers workbook is structured with several key tabs: Budget, which tracks allocations; Caps, outlining spending limits; Trips, containing permit and travel details; Merchant payments, recording paid costs; FX, providing exchange rates; Finance activity, logging payment outcomes; and Travel cancellations, tracking retirement actions.

- [Travel registers](https://docs.google.com/spreadsheets/d/1338nvKD6rgAdLgGRhYCMMlQyDNLK0sE8pvFWrZAaaxg/edit)

**Shae** · Voice · 07:38 PM

Can you tell me more about the claim submissions and validation process?

**Travel Administration Lead** · Voice · 07:38 PM

Employees submit claims by grouping paid costs, and I validate them against receipts, merchant payments, policy caps, and exchange rates. Missing items are referred back to the employee, and late filings go to Finance for an explicit exception.

**Shae** · Voice · 07:38 PM

How are amended or resubmitted claims identified?

**Travel Administration Lead** · Voice · 07:38 PM

Amended or resubmitted claims are identified by a new claim version number and submission date, while previous versions are retained in the historical record for audit purposes.

**Shae** · Voice · 07:38 PM

Okay, what makes a claim complete, incomplete, invalid, or ready for review?

**Travel Administration Lead** · Voice · 07:38 PM

A claim is complete and ready for review when it includes all valid receipts, matching merchant payment proofs, applicable caps for capped categories, correct exchange rates, and adheres to the submission deadline. Incomplete claims are held for missing items, and invalid claims fail to meet policy eligibility rules.

**Shae** · Voice · 07:39 PM

Okay. So, how are duplicate claims or expenses identified?

**Travel Administration Lead** · Voice · 07:39 PM

I compare current requests against payment history and previous batches to ensure that no obligation is paid twice. If a duplicate is detected, it is referred to Finance for resolution before reconciliation continues.

**Shae** · Voice · 07:39 PM

In terms of eligible expenses, which expense categories qualify for reversed reimbursements?

**Travel Administration Lead** · Voice · 07:39 PM

Eligible expenses include transport, conference fees, lodging, and meals. Personal expenses do not qualify, and any unknown categories remain unresolved until defined by Finance.

**Shae** · Voice · 07:39 PM

Are there any applicable spending limits, allowances, and restrictions?

**Travel Administration Lead** · Voice · 07:39 PM

Spending limits apply to lodging and meals based on the destination and payment date. We do not have per diems, and transport and conference expenses are uncapped.

**Shae** · Voice · 07:40 PM

Okay. And how are those allowable amounts determined?

**Travel Administration Lead** · Voice · 07:40 PM

For transport and conference, the allowable amount is the gross cost. For lodging and meals, it is the minimum of the gross supported amount and the daily or nightly cap multiplied by the documented units.

**Shae** · Voice · 07:40 PM

Okay, and for adjustments, how do deductions and reductions and corrections affect allowable amounts?

**Travel Administration Lead** · Voice · 07:40 PM

Adjustments require Finance resolution to reconcile real transfers, and any corrections require rechecking dependent approvals to ensure they match the updated facts.

**Shae** · Voice · 07:40 PM

Is there anything else I should know about the expenses and their submission and validation?

**Travel Administration Lead** · Voice · 07:40 PM

Always remember that all expenses require both a receipt and settled merchant proof, and we must maintain compliance with all policy rules to ensure accurate reimbursement. We have less than three minutes left, so do you need any further information today?

**Shae** · Voice · 07:41 PM

Just if you can give me a little bit of information about any changes or amendments or historical changes and how those are handled.

**Travel Administration Lead** · Voice · 07:41 PM

Historical changes are preserved in the tracking record for audit, and any amendments that change amounts or eligibility invalidate the dependent approvals, requiring a fresh review against the current facts. We have less than two minutes left today.

**Shae** · Voice · 07:41 PM

All right, and thank you so much for taking the time to speak with me. I will reach out if I need any further information.

**Travel Administration Lead** · Voice · 07:41 PM

You are very welcome, and I look forward to assisting you further.
