# Tutor notes: planted data problems (do not give to learners)

These slips are deliberate. Learners should find them in step 6 of each task. Row numbers are the `_index` column.

## Exercise F (mobile money)

| File | Row | Problem | What it teaches |
|---|---|---|---|
| FIS | 37 | Age typed as 999 | Use the reserved codes (−99 don't know), not a placeholder number |
| CB2 | 12, 31 | "Paid for produce" left blank | A blank is not "No"; map to missing |
| GLR2 | 6, 22 | Uses of mobile money recorded although the account answer is "Non" | Missing skip logic in the original form; decide: keep the use, or the ownership answer? |
| All | — | Three different questions | Ownership (FIS, GLR2) ≠ use in the past month (CB2); a 30-day purpose list (FIS, GLR2) ≠ "ever paid for produce" (CB2). Only matching concepts and recall windows may share a variable |
| CB2 | — | "Yes, with help from someone else" | Mirrors `use_pathway` (self / through an intermediary): keep it as its own variable rather than collapsing into Yes |
| GLR2 | — | "Je ne sais pas" on account ownership | A select answer, not a reserved number code: needs a `dont_know` option in the list |
| FIS, GLR2 | — | Operator names in the label (MTN MoMo, Airtel Money; Lumicash, EcoCash) | Country-specific wording belongs in the label, never in the variable or codes |

## Exercise G (cassava marketing)

| File | Row | Problem | What it teaches |
|---|---|---|---|
| Main | 54 | Consent "No": every other field blank | Exclusion is by `adm_consent`, as in the KPI views |
| Main | 23 | "3 products" but only 2 product rows | A count question duplicating a repeat drifts; derive it with `count()` instead |
| Products | 17 | Fresh roots by the basin at 213 RWF (a per-kg price against a 25 kg basin), about 8.5 RWF/kg | Store price per unit and the unit's kg; range-check price per kg by product |
| Products | 41 | Days until payment "-" | Text in a number field; use −99 |
| Main | 6 rows | Consenting respondents with no RUNRES farmer ID | Core field `rsp_program_id` must be required, or people cannot be counted once |
| All | — | Units "Basin (about 25 kg)", "Bag (50 kg)" | Conversion to kg is study-specific (basin size varies): the block needs a unit list plus a kg-per-unit value, not fixed codes alone |
| Main | — | Q7–8 (storage, post-harvest loss) | Overlap with FRM: decide whether they extend FRM or belong in the new block |
