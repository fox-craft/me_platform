# KII guide: pVAM consumption and aflatoxin/fumonisin exposure, Northern Nigeria — revised questionnaire

Key-informant interview guide (vocabulary source code PVM). One record per interview; the stakeholder type selected in rsp_role decides which questions appear, and questions shared by several stakeholder types show the wording for the selected one.

Built from the Standardized Survey Vocabulary v1.2 library blocks. Variable names are shown in brackets; a question marked ⚑ is a study extension proposed for v1.3.


## Interview details and consent [adm]

**1. Interviewer name** [adm_enum_id] (required)  
text  
_From the project enumerator roster (replace the placeholder list in the choices sheet)._

**2. How is this interview administered?** [adm_mode] (required)  
select one: In person (in_person); Phone (CATI) (phone); Online, self-administered (online); Workshop / group setting (workshop); Administrative monitoring (agent follow-up; consent waived) (monitoring)

> Read to the respondent: My name is [ENUMERATOR] and I work with [ORGANISATION] on a study of the association between pro-vitamin A maize consumption and exposure to aflatoxins and fumonisins in Northern Nigeria. We would like to ask about your institution's or group's experience with pVAM. The interview takes about [DURATION] minutes. Your answers are confidential and reported only in combination with others'. Participation is voluntary: you may skip any question or stop at any time.

**3. Does the respondent agree to participate?** [adm_consent] (required)  
select one: Yes (yes); No (no)  
_Record the explicit answer. 'No' ends the interview after the next question._

**4. Does the respondent agree to the interview being audio-recorded?** [adm_consent_record] ⚑ (required) — *shown when adm_consent=yes*  
select one: Yes (yes); No (no)  
_If no, type the key points of each answer in the notes field at the end instead._

**5. Reason given for declining (if any)** [adm_consent_decline] — *shown when adm_consent=no*  
text  
_Optional. Record briefly, then thank the respondent and end._

> Thank the respondent for their time. End the interview here — submit the form so the refusal is recorded.

**6. State** [adm_adm1] (required)  
select one: Kaduna (kaduna); Kano (kano); Katsina (katsina); Other state (other)

**7. Local government area (LGA)** [adm_adm2] (required)  
text

**8. Where is the interview taking place?** [adm_site_type]  
select one: Office (office); Respondent's home (home); Field / farm (field); Meeting or workshop venue (workshop); Market / processing site (market); Other (other)

**9. Record the GPS location of the interview or site** [adm_gps]  
GPS point  
_Optional; skip for phone interviews._


## Key informant [rsp] — *shown when adm_consent=yes*

**10. Which stakeholder are you interviewing today?** [rsp_role] (required)  
select one: Seed company (Premier Seeds, Value Seeds) (seed_co); HarvestPlus / CGIAR representative (harvestplus); National agricultural research (NAR) partner (nar); Maize Association of Nigeria (Kaduna) / farmers' association (maize_assoc); Maize processor (processor); Extension agent (ADP representative) (extension); Women's group / household consumers (FGD) (women_fgd)

**11. Number of participants in the group discussion** [rsp_group_size] ⚑ (required) — *shown when stakeholder = 'women_fgd'*  
integer

**12. Name of the key informant (or of the group, for an FGD)** [rsp_name] (required)  
text

**13. Sex of the key informant** [rsp_sex] (required)  
select one: Female (female); Male (male)  
_For a women's group FGD, record Female._

**14. Phone number of the key informant (optional)** [rsp_phone1]  
text  
_Optional. Digits only, without +234._


## Institution and role [pro] — *shown when adm_consent=yes*

**15. Institution, company or group the informant represents** [pro_org_name] (required)  
text

**16. Informant's position or role in the institution** [pro_org_focus] (required)  
text

**17. Years of experience in the maize sector (optional)** [pro_exp_years]  
integer

**18. Shared question, worded by stakeholder:** [pro_org_desc_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co' or stakeholder = 'harvestplus' or stakeholder = 'processor' or stakeholder = 'extension'*  

- *seed_co*: Can you briefly describe your company's operations in maize seed production and distribution in Kaduna and surrounding regions?
- *harvestplus*: Could you describe your role in pVAM research and dissemination activities in Kaduna or Northern Nigeria?
- *processor*: What type of maize products do you process (e.g. flour, pap, snacks, animal feed)?
- *extension*: Which areas do you cover as an agricultural extension agent?

audio recording

**19. What maize varieties do you currently produce and market (including pVAM and non-pVAM)?** [frm_varieties_txt] ⚑ (required) — *shown when stakeholder = 'seed_co'*  
text

**20. What quantity of maize seed did the company sell in 2024, pVAM and non-pVAM together (metric tonnes)?** [pro_seed_sold_t_2024] ⚑ (required) — *shown when stakeholder = 'seed_co'*  
decimal

**21. What quantity of maize seed did the company sell in 2025, pVAM and non-pVAM together (metric tonnes)?** [pro_seed_sold_t_2025] ⚑ (required) — *shown when stakeholder = 'seed_co'*  
decimal

**22. What percentage of total sales was pro-vitamin A (pVAM) maize?** [pro_pvam_share_pct] ⚑ (required) — *shown when stakeholder = 'seed_co'*  
decimal  
_Percentage, without the sign._

**23. Do you sell directly to farmers or to input dealers?** [pro_sales_channel_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording

**24. Could you specify the pVAM maize varieties you produce and their respective quantities?** [pro_pvam_varieties_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording  
_Get the list of all maize varieties sold._

**25. Do you maintain a database of your major buyers or distributors? If yes, can you describe the type of buyers and average purchase volumes?** [pro_buyer_db_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording

**26. Can you link us up with your five major clients?** [pro_referral_ok] ⚑ (required) — *shown when stakeholder = 'seed_co'*  
select one: Yes (yes); No (no)

**27. What are your peak sales periods and patterns of recurrent purchases?** [pro_sales_peak_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording

**28. What challenges is the company facing with regard to production and sales of pVAM maize seed?** [nds_challenge_prod_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording

**29. What do you know about pVAM maize processors in Kaduna — scale, location and product types?** [pro_processors_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'harvestplus'*  
audio recording

**30. How many members do you currently have in your chapter or association?** [pro_members_n] ⚑ (required) — *shown when stakeholder = 'maize_assoc'*  
integer


## Varieties, land and seed [frm] — *shown when adm_consent=yes*

**31. What is the average farm size of maize growers in your group?** [frm_land] ⚑ (required) — *shown when stakeholder = 'maize_assoc'*  
decimal

**32. Unit of the farm size** [frm_land_unit] (required) — *shown when stakeholder = 'maize_assoc'*  
select one: Hectares (hectare); Acres (acre)

**33. What are the dominant maize varieties grown?** [frm_varieties_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'maize_assoc'*  
audio recording  
_Get the list of all maize varieties cultivated._

**34. Where are the major maize-growing areas among your members (locations, LGAs)?** [frm_areas_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'maize_assoc'*  
audio recording

**35. How do you assess the land area under pVAM cultivation relative to non-pVAM maize?** [frm_area_pvam_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording

**36. Shared question, worded by stakeholder:** [frm_seed_system_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'maize_assoc' or stakeholder = 'processor'*  

- *maize_assoc*: What are the sources of seed (seed companies, input dealers, local or open markets, NGOs, previous harvests, etc.)?
- *processor*: What are your sources of maize grain (seed companies, input dealers, local or open markets, NGOs, own harvest, etc.)?

audio recording

**37. Shared question, worded by stakeholder:** [frm_storage_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'maize_assoc' or stakeholder = 'women_fgd'*  

- *maize_assoc*: What are the main post-harvest storage and processing practices?
- *women_fgd*: How do you preserve your maize grains?

audio recording


## Knowledge and research [kno] — *shown when adm_consent=yes*

**38. How well have pVAM maize varieties adapted to the agro-ecological zones in Northern Nigeria?** [kno_adapt_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'nar'*  
audio recording

**39. What research findings exist regarding yield performance, pest resistance or soil suitability?** [kno_findings_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'nar'*  
audio recording

**40. What ongoing or completed trials exist for pVAM varieties in the region?** [kno_trials_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'nar'*  
audio recording

**41. How are findings shared with seed companies, extension agents or farmers?** [kno_dissem_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'nar'*  
audio recording

**42. Could you share available data or findings from recent surveys or annual reports on pVAM production and adoption in Kaduna?** [kno_data_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'harvestplus'*  
audio recording  
_Request a link to available datasets from previous pVAM studies._

**43. What level of awareness do farmers have about pVAM maize varieties?** [kno_farmer_aware] ⚑ (required) — *shown when stakeholder = 'extension'*  
select one: Very high (5); High (4); Moderate (3); Low (2); Very low (1)  
_Rated by the key informant (rater = respondent)._

**44. Tell us more about farmers' awareness of pVAM varieties (well-informed or not).** [kno_farmer_aware_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'extension'*  
audio recording

**45. Have you heard of, or consumed, pro-vitamin A maize before?** [kno_pvam_aware] ⚑ (required) — *shown when stakeholder = 'women_fgd'*  
select one: Yes (yes); No (no)

**46. Tell us how you came to know of pro-vitamin A maize.** [kno_pvam_aware_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'women_fgd' and kno_pvam_aware=yes*  
audio recording

**47. If yes, what do you call it locally?** [kno_local_name_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'women_fgd' and kno_pvam_aware=yes*  
audio recording

**48. Are you aware of any health benefits associated with pro-vitamin A maize?** [kno_health_benefit] ⚑ (required) — *shown when stakeholder = 'women_fgd'*  
select one: Yes (yes); No (no)

**49. Which health benefits are you aware of?** [kno_health_benefit_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'women_fgd' and kno_health_benefit=yes*  
audio recording


## Adoption and preferences [use] — *shown when adm_consent=yes*

**50. Approximately how many maize farmers do you support or engage with regularly?** [use_supported_n] (required) — *shown when stakeholder = 'extension'*  
integer

**51. Shared question, worded by stakeholder:** [use_var_pref_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'harvestplus' or stakeholder = 'maize_assoc' or stakeholder = 'processor'*  

- *harvestplus*: Which pVAM varieties have shown the highest adoption or performance in Kaduna?
- *maize_assoc*: Which maize varieties (pVAM and non-pVAM) are most preferred among members?
- *processor*: Which maize varieties do you prefer to source, and why?

audio recording

**52. Shared question, worded by stakeholder:** [use_motivation_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co' or stakeholder = 'harvestplus' or stakeholder = 'maize_assoc' or stakeholder = 'women_fgd'*  

- *seed_co*: What factors influence adoption or rejection (e.g. yield, colour preference, market price, taste)?
- *harvestplus*: Are there specific agronomic traits (yield, drought tolerance, maturity, etc.) that influence farmers' preferences?
- *maize_assoc*: What influences their variety choice — yield, taste, market price or seed availability?
- *women_fgd*: What influences your household's choice of maize type (taste, colour, cost, availability, health benefits)?

audio recording

**53. What proportion of farmers in your group currently plant pVAM maize?** [use_pvam_share] ⚑ (required) — *shown when stakeholder = 'maize_assoc'*  
select one: 0% (0); 1-10% (1); 11-40% (2); 41-60% (3); 61-90% (4); 91-100% (5)

**54. Tell us more about how many of your farmers plant pVAM maize.** [use_pvam_share_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'maize_assoc'*  
audio recording

**55. How has pVAM adoption evolved over recent years in your experience?** [out_adopt_trend_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'harvestplus'*  
audio recording

**56. What is the estimated pVAM adoption rate in your area (percentage of maize farmers)?** [use_adopt_rate_pct] ⚑ (required) — *shown when stakeholder = 'extension'*  
decimal

**57. Are there any value-chain interventions or partnerships that have influenced adoption or awareness?** [exp_interventions_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'harvestplus'*  
audio recording


## Perceptions [per] — *shown when adm_consent=yes*

**58. Shared question, worded by stakeholder:** [per_accept_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co' or stakeholder = 'extension'*  

- *seed_co*: How would you describe farmers' acceptance and adoption of pVAM varieties compared with white maize? Which, in the company's opinion, is more acceptable?
- *extension*: What are farmers' perceptions of pVAM varieties compared with white maize?

audio recording

**59. What type of maize do you prefer?** [per_pref_type] ⚑ (required) — *shown when stakeholder = 'women_fgd'*  
select one: White maize (white); Yellow maize (yellow); Pro-vitamin A maize (pVAM) (pvam)

**60. Why do you prefer that type of maize?** [per_pref_why_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'women_fgd'*  
audio recording


## pVAM compared with conventional maize [cmp] — *shown when adm_consent=yes*

**61. Shared question, worded by stakeholder:** [cmp_pvam_quality_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'nar' or stakeholder = 'processor'*  

- *nar*: How do pVAM varieties compare with conventional maize in terms of input requirements?
- *processor*: How do pVAM varieties compare in terms of quality, colour, taste or ease of processing?

audio recording


## Maize consumption [fsn] — *shown when adm_consent=yes*

**62. How often do you consume maize and maize-based products?** [fsn_maize_freq] ⚑ (required) — *shown when stakeholder = 'women_fgd'*  
select one: Daily or almost daily (5); A few times a week (4); About once a week (3); About once a month (2); Less than monthly (1); Never (0)

**63. In what form do you consume maize (products mainly eaten)?** [fsn_maize_forms_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'women_fgd'*  
audio recording


## Challenges and recommendations [nds] — *shown when adm_consent=yes*

**64. What challenges is the company facing with regard to adoption and acceptability of pVAM maize?** [nds_challenge_adopt_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co'*  
audio recording

**65. Are there storage or quality challenges specific to pVAM maize?** [nds_challenge_store_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'processor'*  
audio recording

**66. Shared question, worded by stakeholder:** [nds_challenge_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co' or stakeholder = 'harvestplus' or stakeholder = 'nar' or stakeholder = 'maize_assoc' or stakeholder = 'processor' or stakeholder = 'extension' or stakeholder = 'women_fgd'*  

- *seed_co*: What other challenges do you face in producing or marketing pVAM maize?
- *harvestplus*: What are the main barriers to scaling up pVAM in the region?
- *nar*: What are the main agronomic or institutional challenges in promoting pVAM varieties?
- *maize_assoc*: What challenges do farmers face in sourcing, growing and marketing pVAM maize (e.g. seed availability, fertiliser cost, storage)?
- *processor*: What are your main challenges as a maize processor?
- *extension*: What challenges do farmers report regarding pVAM maize (access, performance, storage)?
- *women_fgd*: What challenges do you face in accessing or preparing pVAM maize?

audio recording

**67. Shared question, worded by stakeholder:** [nds_improve_rec] ⚑ (required when recording is consented) — *shown when stakeholder = 'seed_co' or stakeholder = 'harvestplus' or stakeholder = 'nar' or stakeholder = 'maize_assoc' or stakeholder = 'processor' or stakeholder = 'extension' or stakeholder = 'women_fgd'*  

- *seed_co*: What would you recommend to improve seed production, distribution and adoption of pVAM varieties?
- *harvestplus*: What recommendations would you make for enhancing adoption and data tracking for future studies?
- *nar*: What research or policy actions would you recommend moving forward?
- *maize_assoc*: What recommendations would you make to improve adoption and productivity?
- *processor*: What recommendations would you give for improving the supply and use of pVAM maize?
- *extension*: What recommendations do you have for improving awareness and adoption?
- *women_fgd*: What suggestions do you have for improving its availability or awareness in your community?

audio recording

**68. Key points of the interview, by question (recording declined)** [pvm_notes_txt] ⚑ (required) — *shown when adm_consent_record=no*  
text  
_Type the key points of each answer, in the order the questions were asked._


## Closing [cls] — *shown when adm_consent=yes*

**69. Interviewer observations (optional)** [cls_enum_comment]  
text

**70. Anything else the informant wants to add (optional)** [cls_resp_comment]  
text
