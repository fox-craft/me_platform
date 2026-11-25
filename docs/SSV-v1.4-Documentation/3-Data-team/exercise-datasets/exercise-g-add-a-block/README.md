# Exercise G dataset: adding a new block (cassava marketing)

**Synthetic data for training.** Every record is invented; names, phone numbers and farmer IDs are fictitious. The districts, sectors, products, units and price ranges (Rwandan francs, 2025) are realistic. Regenerate with `make_exercise_datasets.py` (fixed seed, identical output).

## The situation

RUNRES Phase II surveyed cassava farmer-processors in southern Rwanda after Season 2025A, to learn what they sell, to whom, at what price and how they are paid. ECO records revenue and income, but no SSV module describes a sale: the product, quantity and unit, the price, the buyer, the place, the transport, the payment. The questions form a coherent group, asked once per product sold. That makes them a candidate for a new block rather than additions to an existing one.

| File | Contents | Records |
|---|---|---|
| `mkt_runres_cassava_marketing_2025a_rw.csv` | One row per interview (farmer) | 80 |
| `mkt_runres_cassava_marketing_2025a_rw_products.csv` | One row per product sold (the repeat), linked by `_parent_index` | 119 |

## The questionnaire as asked

**Respondent and household** (asked of everyone)
1. Consent obtained? *Yes / No*
2. District; Sector
3. Respondent name; Sex; Age; Phone number; RUNRES farmer ID
4. Member of a cassava cooperative? *Yes / No*

**Marketing** (asked of everyone who consented)
5. Did you sell any cassava or cassava products in Season 2025A? *Yes / No*
6. How many different products did you sell?
7. How do you store cassava products before selling? *Sacks in the house / Raised platform or granary / Left in the ground until sold / Cooperative store*
8. About how much of your cassava harvest was lost after harvest (rotting, pests, theft)? *None / Less than a quarter / About a quarter / About half / More than half*
9. Main problems in selling cassava *(select all)*: Low prices; No buyers nearby; High transport cost; Poor roads; Product rejected for quality; Late payment; Other (specify)
10. Where do you get price information? *(select all)*: Radio; Phone call / SMS; Other farmers; Traders; Cooperative; Visiting the market
11. Do you have a written or verbal agreement with any buyer for next season? *Written contract / Verbal agreement / No agreement*

**For each product sold** (repeat)
12. Product sold: Fresh roots; Dried chips (makopi); Cassava flour; HQCF (high-quality cassava flour); Peels for animal feed (HQCPF)
13. Quantity sold, and unit: kg; Basin (about 25 kg); Bag (50 kg); Bag (100 kg)
14. Price per unit (RWF)
15. Main buyer: Middleman / trader; Consumers at local market; Processor / factory; Cooperative; Institution (school, hospital); Shop / retailer; Livestock keeper; Feed processor
16. Where sold: At the farm gate; Local market; Cooperative collection point; Processing plant; Kigali market
17. Distance to point of sale (km)
18. Transport to point of sale: On foot / head; Bicycle; Motorbike; Truck / pickup; Buyer collected
19. How were you paid? *Cash on delivery / Mobile money / Paid later (credit)*
20. Days until payment received

## The task

1. **Sort the questions.** For each question, say whether it is already in the vocabulary (which variable), belongs as an extension of an existing module, or is new. Questions 1–4 should map onto ADM and RSP; check 7–8 against FRM and ECO.
2. **Make the case for a block.** Show that the new questions form one concept, recur beyond one project, and do not fit an existing module. Give the block a code, a prefix that clashes with none of the 26, and its number (27).
3. **Design the block.** Name every variable (Rules 1 and 2), choose types, and decide the answer lists. Decide which lists are vocabulary lists (fixed codes) and which are study lists (replaced per study). Design the repeat for product sales, and decide how quantity and unit become a comparable amount (kg) and price per kg.
4. **Core fields.** Check the four core fields against this survey, and decide what the block's [DESIGN REQUIRED] or [PATTERN] notes should tell designers.
5. **Map the data.** Write the crosswalk rows for the export, including the repeat, and the recoding of labels to codes.
6. **Check the data.** List the problems you would raise with the project before loading. A few were left in on purpose, including one that would distort the price per kg.
7. **KPIs.** Say which existing KPI, if any, could use the block, and what new indicator it makes possible (for example, the share of sales paid by mobile money; compare Exercise F).
