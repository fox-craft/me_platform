# Exercise F dataset: extending a block (mobile money)

**Synthetic data for training.** Every record is invented; names, phone numbers and IDs are fictitious. Places, operators and answer patterns are realistic. Regenerate with `make_exercise_datasets.py` (fixed seed, identical output).

## The situation

Three 2025 surveys asked about mobile money. None of them could take the question from the SSV, because the vocabulary has no mobile-money question. Each designer therefore added a study question of their own, as Part 4, Step 7 of the guide tells them to. The warehouse's drift report now lists the same concept under three study codes. That is the signal for a vocabulary extension: a concept that recurs across projects and belongs in an existing module.

| File | Survey | Country, language | Records |
|---|---|---|---|
| `fis_ict4bxw_farmer_impact_2025_rw.csv` | ICT4BXW Farmer Impact Survey 2025 | Rwanda, English | 60 |
| `cb2_whatsapp_chatbot_followup_2025_rw.csv` | WhatsApp Chatbot follow-up 2025 | Rwanda, English | 45 |
| `glr2_aid-i_seed_followup_2025_bi.csv` | AID-I GLR seed-distribution follow-up 2025 | Burundi, French | 40 |
| `drift_report_excerpt.csv` | The drift report (query 1 of `checks.sql`, unmapped paths) for these surveys | | 9 |

The exports are Kobo label exports, as a project would send them; the drift report shows the stored codes (`example_value`). In the exports, answers appear as labels and a select-multiple question has a text column followed by one 0/1 column per option.

## The questions as asked

**ICT4BXW Farmer Impact Survey (fis_)**
1. Do you have a mobile money account (MTN MoMo or Airtel Money)? *Yes / No*
2. In the last 30 days, what did you use mobile money for? *(select all)* Send money; Receive money; Pay for inputs (seed, fertilizer); Receive payment for crops; Buy airtime; Pay school fees; Save money; Other
3. Other use, specify

**WhatsApp Chatbot follow-up (cb_)**
1. Have you used mobile money in the past month? *Yes, by myself / Yes, with help from someone else / No / I don't know what mobile money is*
2. Have you ever been paid for your produce through mobile money? *Yes / No / Don't remember*

**AID-I GLR seed follow-up (glr_, French)**
1. Possédez-vous un compte mobile money (Lumicash, EcoCash) ? *Oui / Non / Je ne sais pas*
2. Pour quoi avez-vous utilisé le mobile money au cours des 30 derniers jours ? *(choix multiples)* Envoyer de l'argent; Recevoir de l'argent; Payer des intrants; Recevoir le paiement de la récolte; Acheter du crédit; Épargner; Autre
3. Autre, précisez

## The task

1. **Is it really missing?** Search the vocabulary (TEC, USE, ECO) for anything that already covers these questions. Note what comes close and why it does not fit.
2. **Which module?** Decide which existing module the new questions belong in, and why.
3. **Which concepts?** The three surveys do not ask the same thing. Separate the concepts (account ownership, use in a recall window, purposes of use, being paid for produce), and note each one's recall window and who did the transaction.
4. **Name and code them.** Propose a variable name, label, type and answer list for each concept, following Rules 1–3. Reuse an existing scale where one fits; propose a new one only where none does.
5. **Map the old data.** For each study column in the drift report, write the crosswalk row that maps it onto your new variable, with the recoding of its answers. Say which columns cannot be mapped, and why.
6. **Check the data.** List the data problems you would raise with each project before mapping. A few were left in on purpose.
