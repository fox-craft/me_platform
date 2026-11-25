# Reviewing outcomes and data logs

The pipeline writes every result as a **new** (unverified) outcome. Reviewers decide what the dashboards trust.

## Outcome states

| State | Meaning | Who sees it |
|---|---|---|
| **New** | just computed, unreviewed | most roles; not roles limited to published data |
| **Verified** | approved | everyone with dashboard access, including published-only roles |
| **Flagged** | questioned, needs attention | reviewers |
| *(deleted)* | rejected: removed from the data | nobody |

## Review outcomes

**Admin → Data → Outcomes** (needs permission to validate or approve):

1. Filter to what you are reviewing (project, KPI, period, status).
2. Open an outcome's **drawer** to see the contributing **submissions** only (the ones that produced that value).
3. **Approve** (verify) or **flag** rows, singly or in bulk; **reject** deletes them.

Verification and flagging record who did it and when. A later pipeline run does **not** overwrite verified or manual
values: it skips those cells.

## Data logs

**Admin → Data → Data logs** lists each load of a form's submissions: the project, the form, **last synced**, and a
drawer with all submissions of that load. Use it to confirm that fresh data arrived.

!!! note "Raw answers are protected"
    Submissions' answers are shown only to people with the sensitive-data permission.
