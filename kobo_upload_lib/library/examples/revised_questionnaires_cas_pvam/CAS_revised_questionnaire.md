# BioSSA Season 02 WB3 Cassava 2024 CAS1 — revised questionnaire

Cassava field-trial plot-measurement form (vocabulary source code CAS). One record per plot visit; no respondent, no consent (administrative mode).

Built from the Standardized Survey Vocabulary v1.2 library blocks. Variable names are shown in brackets; a question marked ⚑ is a study extension proposed for v1.3.


## Enumerator details and visit [adm]

**1. How will you enter the enumerator ID?** [adm_enum_entry] ⚑ (required)  
select one: Scan barcode (scan); Enter manually (manual)  
_Choose 'Enter manually' only if scanning the barcode is not possible._

**2. Scan the enumerator barcode** [adm_enum_scan] ⚑ (required) — *shown when adm_enum_entry='scan'*  
barcode scan  
_If scanning fails, go back and choose manual entry._

**3. Enter the enumerator ID** [adm_enum_typed] ⚑ (required) — *shown when adm_enum_entry='manual'*  
text  
_3 digits (001, 010, 050)._

> Welcome, enumerator ${adm_enum_id}.

**4. Trial site** [adm_adm1] (required)  
select one: Trial site 1 (replace with the trial's sites) (site_1); Trial site 2 (site_2); Trial site 3 (site_3)

**5. Data collection date** [adm_date] ⚑ (required)  
date  
_Defaults to today. Change it only when entering a field sheet from an earlier day._

**6. Record GPS for the plot** [adm_gps] (required)  
GPS point  
_Wait for the accuracy to drop below 10 m where possible._


## Plot measurements [plt]


### Plot identification [plt_id]

**7. How will you enter the plot ID?** [plt_id_entry] ⚑ (required)  
select one: Scan barcode (scan); Enter manually (manual)  
_Choose 'Enter manually' only if scanning the barcode is not possible._

**8. Scan the plot barcode** [plt_id_scan] ⚑ (required) — *shown when plt_id_entry='scan'*  
barcode scan  
_If scanning fails, go back and choose manual entry._

**9. Enter the plot ID** [plt_id_typed] ⚑ (required) — *shown when plt_id_entry='manual'*  
text  
_3 digits (001, 010, 100)._

> Plot details — country: ${plt_country}; year: ${plt_year}; season: ${plt_season}; crop: ${plt_crop}; plot number: ${plt_plot_number}; treatment: ${adm_study_arm}; rep: ${adm_study_rep}; unique ID: ${plt_unique_id}

**10. Weeks after planting (WAP)** [plt_wap] ⚑ (required)  
integer

**11. What data will you collect today?** [plt_measures] ⚑ (required)  
select all that apply: Unforeseen observation (observation); Planting date (planting); Replanting date (replanting); Plant number (plants); Plant height (height); Leaf number (leaves); SPAD (spad); Harvest (harvest); Pest and disease (pest_disease); Soil sampling (soil); Microbiological determinations (microbial); Stem number (stems)


### Unforeseen observation [plt_obs] — *shown when 'observation' is among the measurements*

**12. Describe the unexpected events and their effects in the plot** [plt_observation] (required) — *shown when 'observation' is among the measurements*  
text

**13. Date of the unexpected event in the plot** [plt_observation_date] ⚑ (required)  
date


### Planting and replanting [plt_dates] — *shown when 'planting' is among the measurements or 'replanting' is among the measurements*

**14. What day was the cassava planted?** [plt_plant_date] ⚑ (required) — *shown when 'planting' is among the measurements*  
date

**15. Replanting date** [plt_replant_date] ⚑ (required) — *shown when 'replanting' is among the measurements*  
date

**16. Select all plants that have been replanted in this plot** [plt_replant_plants] ⚑ (required) — *shown when 'replanting' is among the measurements*  
select all that apply: None (none); Plant number 1 (p1); Plant number 2 (p2); Plant number 3 (p3); Plant number 4 (p4); Plant number 5 (p5); Plant number 6 (p6); Plant number 7 (p7); Plant number 8 (p8); Plant number 9 (p9)

**17. Number of plants in this plot** [plt_stand] (required) — *shown when 'plants' is among the measurements*  
integer


### Per-plant measurements [plt_per_plant] — *shown when 'height' is among the measurements or 'stems' is among the measurements or 'leaves' is among the measurements*

> Plant height is measured on the 9 centre plants of the net plot; stem number and living leaves on 5 selected plants. Put 0 if the plant is dead.


#### Plant N — repeated once per plant (9 when height is measured, else 5) [plt_plants]

**18. Plant N: height (cm)** [plant_height_cm] ⚑ (required) — *shown when 'height' is among the measurements*  
decimal  
_0 = plant is dead_

**19. Plant N: number of stems** [plant_stems_n] ⚑ (required) — *shown when 'stems' is among the measurements and this is one of the first 5 plants*  
integer

**20. Plant N: number of living leaves** [plant_leaves_n] ⚑ (required) — *shown when 'leaves' is among the measurements and this is one of the first 5 plants*  
integer

**21. Leaf chlorophyll concentration (SPAD)** [plt_spad] ⚑ (required) — *shown when 'spad' is among the measurements*  
decimal


### Harvest in plot [plt_hv] — *shown when 'harvest' is among the measurements*

**22. Harvest date in plot** [plt_hv_date] ⚑ (required)  
date

**23. Presence of roots with rot** [plt_hv_rot] ⚑ (required)  
select one: Yes (yes); No (no)

**24. Number of roots affected by pests** [plt_hv_pest_roots_n] ⚑ (required)  
integer


#### Harvest fraction: [fraction] — repeated once per fraction (8) [plt_hv_fractions]

> **[fraction]**

**25. [fraction]: number in plot** [hv_count] ⚑ (required) — *shown when hv_fraction='roots_mkt' or hv_fraction='roots_small' or hv_fraction='roots_rot'*  
integer

**26. [fraction]: fresh mass in plot** [hv_mass] ⚑ (required)  
decimal  
_The source protocol records this fraction in ${hv_unit_hint}._

**27. Unit of the fresh mass** [hv_mass_unit] ⚑ (required)  
select one: kg (kg); g (g)

**28. [fraction]: fresh mass of the sample sent to the agronomy lab (g)** [hv_sample_mass_g] ⚑ (required) — *shown when hv_fraction='leaves' or hv_fraction='green_stem' or hv_fraction='lign_stem' or hv_fraction='stakes' or hv_fraction='feeder_roots' or hv_fraction='roots_mkt'*  
decimal  
_Take a sample, weigh it, label it and send it to the agronomy lab._

**29. Harvest sampling date** [plt_hv_sample_date] ⚑ (required)  
date  
_Date the lab samples were taken._


### Pest and disease [plt_pd] — *shown when 'pest_disease' is among the measurements*

**30. Are the plants in this plot suffering from any problem?** [plt_pd_any] ⚑ (required)  
select one: Yes (yes); No (no)

**31. What are the plants suffering from?** [plt_pd_type] ⚑ (required) — *shown when plt_pd_any=yes*  
select all that apply: Disease (disease); Pest (pest)

**32. How many plant diseases are present in the plot?** [plt_pd_disease_n] ⚑ (required) — *shown when plt_pd_type includes 'disease'*  
integer

> Now name and rate the most important diseases present in this plot (up to 5).


#### Disease N — repeated up to 5 times [plt_pd_diseases] — *shown when plt_pd_disease_n > 0*

**33. Disease N** [pd_disease] ⚑ (required)  
select one: Cassava mosaic disease (CMD) (cmd); Cassava brown streak disease (CBSD) (cbsd); Cassava bacterial blight (CBB) (cbb); Cassava anthracnose disease (anthracnose); Root rot (root_rot); Other (specify) (other)

**34. Other (specify)** [pd_disease_oth] ⚑ (required) — *shown when pd_disease includes 'other'*  
text

**35. Severity of this disease in the plot (rated by the enumerator)** [pd_disease_level] ⚑ (required)  
select one: Very high (5); High (4); Moderate (3); Low (2); Very low (1)

**36. How many plant pests are present in the plot?** [plt_pd_pest_n] ⚑ (required) — *shown when plt_pd_type includes 'pest'*  
integer

> Now name and rate the most important pests present in this plot (up to 5).


#### Pest N — repeated up to 5 times [plt_pd_pests] — *shown when plt_pd_pest_n > 0*

**37. Pest N** [pd_pest] ⚑ (required)  
select one: Whitefly (whitefly); Cassava mealybug (mealybug); Cassava green mite (green_mite); Grasshoppers (grasshopper); Termites (termites); Rodents (rodents); Other (specify) (other)

**38. Other (specify)** [pd_pest_oth] ⚑ (required) — *shown when pd_pest includes 'other'*  
text

**39. Severity of this pest in the plot (rated by the enumerator)** [pd_pest_level] ⚑ (required)  
select one: Very high (5); High (4); Moderate (3); Low (2); Very low (1)

**40. Number of plants with shoots cut off by pests in this plot** [plt_pd_shoots_cut_n] ⚑ (required) — *shown when plt_pd_type includes 'pest'*  
integer


### Soil sampling [plt_soil] — *shown when 'soil' is among the measurements*

> Collect soil samples as per the protocol. Label each sample and send them to the soil lab.

**41. Soil sample date** [plt_soil_date] ⚑ (required)  
date


### Microbiological determinations [plt_micro] — *shown when 'microbial' is among the measurements*

> Take a root sample in each plot, label it and send it to the microbial lab.

**42. Date of sampling for the microbial lab** [plt_micro_date] ⚑ (required)  
date


## Closing [cls]

**43. Enumerator comments on this visit (optional)** [cls_enum_comment]  
text
