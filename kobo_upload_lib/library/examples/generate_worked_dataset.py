#!/usr/bin/env python3
"""Generate the worked dataset: realistic, hand-shaped responses to the three
block-built questionnaires, engineered so that every KPI aggregation rule is
visible in a handful of rows.

Questionnaires (built by build_*_form.py in this folder):
  Tracer II  (tracer_ii_from_blocks.xlsx)  program E4D, project OLAM-LI   40 interviews
  EF2        (ef2_from_blocks.xlsx)        program BXW, project BXW-APP   60 interviews
  CB         (cb_from_blocks.xlsx)         program BXW, project BXW-CHAT  35 interviews

Engineered properties (all deterministic, seed 11):
  * The 13 farmer promoters interviewed in EF2 are the same people (same
    rsp_program_id) as 13 of the chatbot users in CB -> the BXW program's
    KPI 6 is 65 distinct people, not 46 + 32 = 78.
  * Sex ratios differ by project (43.5 % female among EF2's trained, 28.1 %
    among CB's), so the program share (38.5 %) is neither project's share nor
    their mean (35.8 %).
  * Six interviews refuse consent (2 + 3 + 1): in the spine with consent =
    false, absent from every KPI value.
  * Targets are set so that the dashboard shows all three statuses.
  * Tracer II has no use_ever_own question, so KPI 12 for OLAM-LI is 0 — a
    number that looks like a finding and is really "not measured".

Outputs (worked_dataset/):
  tracer_ii_submissions.json, ef2_submissions.json, cb_submissions.json
      arrays of records exactly as KoboToolbox's API returns them
  worked_dataset_load.sql
      psql script: hierarchy, assets, every submission, targets, admin metrics,
      crosswalk — run from the repository root against a database with
      schema.sql, views.sql and org_schema.sql applied
"""
import json
import os
import random
from datetime import datetime, timedelta

from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "worked_dataset")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(11)

# ---------------------------------------------------------------- helpers ----
def lists_of(xlsx):
    """choice lists of a built form: list_name -> [(name, adm1, adm2, adm3)]"""
    ws = load_workbook(os.path.join(HERE, xlsx))["choices"]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        out.setdefault(r[0], []).append((r[1], r[3] or "", r[4] or "", r[5] or ""))
    return out


def names_in(lst, exclude=("other",)):
    return [n for n, *_ in lst if n not in exclude]


def pick(lst, k=None, exclude=("other",)):
    opts = names_in(lst, exclude)
    if k is None:
        return rng.choice(opts)
    return " ".join(rng.sample(opts, min(k, len(opts))))


def stamp(base, i, spread_days, start_hour=8):
    d = base + timedelta(days=rng.randint(0, spread_days), hours=rng.randint(start_hour, 17), minutes=rng.randint(0, 59))
    return d


def meta(sub_id, version, when, dur_min):
    start = when - timedelta(minutes=dur_min)
    return {
        "_id": sub_id,
        "_uuid": f"{rng.getrandbits(48):012x}-{sub_id:04d}-4ssv-worked-{rng.getrandbits(48):012x}",
        "_submission_time": when.strftime("%Y-%m-%dT%H:%M:%S"),
        "_status": "submitted_via_web",
        "__version__": version,
        "start": start.strftime("%Y-%m-%dT%H:%M:%S.000+03:00"),
        "end": when.strftime("%Y-%m-%dT%H:%M:%S.000+03:00"),
        "today": when.strftime("%Y-%m-%d"),
    }


UG_FAMILY = ["Nandudu", "Wanyenya", "Mutonyi", "Namono", "Wamboga", "Kutosi", "Masaba", "Nabutuwa", "Wanyama", "Nafuna",
             "Mukhwana", "Khaukha", "Nabwire", "Wabwire", "Gimono", "Wandera", "Nabude", "Wakhungu", "Nambozo", "Masinde"]
UG_FIRST_F = ["Rebecca", "Grace", "Sarah", "Mary", "Betty", "Esther", "Agnes", "Florence", "Rose", "Jane", "Irene", "Ruth"]
UG_FIRST_M = ["Moses", "Peter", "David", "Fred", "Patrick", "Robert", "James", "Stephen", "Joseph", "Michael", "Henry", "Simon"]
RW_FAMILY = ["Habimana", "Mukamana", "Uwimana", "Niyonsaba", "Nsengiyumva", "Mukashema", "Hakizimana", "Nyiraneza", "Mutuyimana",
             "Musabyimana", "Nzabonimpa", "Uwizeyimana", "Ndayambaje", "Mukandori", "Twahirwa", "Nyirahabimana", "Bizimana",
             "Uwamahoro", "Munyaneza", "Mukamurenzi", "Ntawukuriryayo", "Ingabire", "Kwizera", "Mutesi", "Rukundo", "Uwera"]
RW_FIRST_F = ["Marie Claire", "Vestine", "Alphonsine", "Beatrice", "Claudine", "Josiane", "Odette", "Chantal", "Francine",
              "Immaculee", "Jeannette", "Esperance", "Goreth", "Speciose", "Clementine"]
RW_FIRST_M = ["Jean Bosco", "Emmanuel", "Theoneste", "Innocent", "Etienne", "Samuel", "Faustin", "Vianney", "Alphonse",
              "Celestin", "Eric", "Fabien", "Gaspard", "Jean de Dieu", "Sylvestre", "Anastase", "Damascene"]


def person(sex, family, first_f, first_m):
    return f"{rng.choice(family)} {rng.choice(first_f if sex == 'female' else first_m)}"


# ------------------------------------------------------------ Tracer II ------
def tracer_records():
    L = lists_of("tracer_ii_from_blocks.xlsx")
    example = json.load(open(os.path.join(HERE, "tracer_ii_example_submission.json")))
    recs = [example]
    base = datetime(2026, 9, 8, 9, 0)
    # 39 more: sub_id 502..540; refusals at 517 and 533; sex plan 22 F / 16 M among 38 consented
    sexes = ["female"] * 21 + ["male"] * 16          # example record is female -> 22 F
    rng.shuffle(sexes)
    trained_plan = [True] * 29 + [False] * 8          # + example (trained) -> 30 trained of 38
    rng.shuffle(trained_plan)
    si = ti = 0
    for sub_id in range(502, 541):
        when = stamp(base, sub_id, 12)
        rec = meta(sub_id, "vTRACERII2026090801", when, rng.randint(48, 75))
        enum = pick(L["enumerators"])
        adm1 = pick(L["adm1"])
        adm2 = rng.choice([n for n, a1, _, _ in L["adm2"] if a1 == adm1])
        rec.update({"adm/adm_enum_id": enum, "adm/adm_mode": "in_person"})
        if sub_id in (517, 533):
            rec.update({"adm/adm_consent": "no",
                        "adm/adm_consent_decline": rng.choice(["Busy at the coffee store; asked us to come another day",
                                                               "Husband not at home, did not want to answer alone"]),
                        "adm/adm_adm1": adm1, "adm/adm_adm2": adm2, "adm/adm_site_type": "home"})
            recs.append(rec)
            continue
        sex = sexes[si]; si += 1
        trained = trained_plan[ti]; ti += 1
        rec.update({"adm/adm_consent": "yes", "adm/adm_consent_undstd": "yes", "adm/adm_eligible": "yes",
                    "adm/adm_adm1": adm1, "adm/adm_adm2": adm2, "adm/adm_site_type": rng.choice(["home", "home", "field"]),
                    "adm/adm_gps": f"{rng.uniform(1.18, 1.35):.4f} {rng.uniform(34.20, 34.40):.4f} {rng.uniform(1250, 1700):.1f} {rng.uniform(4, 12):.1f}"})
        age = rng.randint(22, 68)
        pid = f"OLM-{'SRK' if adm1 == 'sironko' else 'BLB'}-{rng.randint(1000, 9999):05d}"
        rec.update({"rsp/rsp_name": person(sex, UG_FAMILY, UG_FIRST_F, UG_FIRST_M), "rsp/rsp_sex": sex, "rsp/rsp_age": age,
                    "rsp/rsp_marital": rng.choice(["married"] * 6 + ["widowed", "single", "divorced"]),
                    "rsp/rsp_phone1": f"+2567{rng.randint(50000000, 89999999)}", "rsp/rsp_program_id": pid,
                    "rsp/rsp_farmer_type": rng.choice("abcd"), "rsp/rsp_recontact": rng.choice(["yes"] * 4 + ["no"])})
        if rec["rsp/rsp_recontact"] == "yes":
            rec.update({"rsp/rsp_recontact_sms": rng.choice(["yes", "yes", "no"]), "rsp/rsp_recontact_number": rec["rsp/rsp_phone1"]})
        head = rng.choice(["yes", "yes", "no"]) if sex == "male" else rng.choice(["yes", "no", "no"])
        size = rng.randint(3, 10)
        n_m = rng.randint(1, size - 1)
        bands = [0, 0, 0, 0, 0]
        for _ in range(size):
            bands[rng.choice([0, 1, 1, 2, 2, 3, 3, 3, 4])] += 1
        rec.update({"hhd/hhd_head": head, "hhd/hhd_type": rng.choice(["live_together"] * 5 + ["spouse_away", "single_parent"]),
                    "hhd/hhd_size": size, "hhd/hhd_n_m": n_m, "hhd/hhd_n_f": size - n_m,
                    "hhd/hhd_age_u7": bands[0], "hhd/hhd_age_7_14": bands[1], "hhd/hhd_age_15_24": bands[2],
                    "hhd/hhd_age_25_64": bands[3], "hhd/hhd_age_65p": bands[4],
                    "hhd/hhd_max_educ": rng.choice(["none", "literate", "primary", "primary", "secondary", "post_secondary"])})
        if head == "no":
            rec.update({"hhd/hhd_position": rng.choice(["spouse", "spouse", "joint_head", "family_member"]),
                        "hhd/hhd_head_name": person("male" if sex == "female" else "female", UG_FAMILY, UG_FIRST_F, UG_FIRST_M)})
        land = round(rng.uniform(0.5, 6.0), 1)
        crops = "coffee " + pick(L["frm_crops"], rng.randint(1, 4), exclude=("other", "coffee"))
        n_lv = rng.randint(0, 4)
        rec.update({"frm/frm_land": land, "frm/frm_land_unit": "acre", "frm/frm_land_coffee": round(min(land, rng.uniform(0.25, land)), 1),
                    "frm/frm_crops": crops, "frm/frm_livestock_n": n_lv})
        if n_lv:
            sp = rng.sample(names_in(L["lvstk_species"]), n_lv)
            rec["frm/frm_livestock"] = [{"frm/frm_livestock/lvstk_species": s,
                                         "frm/frm_livestock/lvstk_n": rng.randint(1, 3) if s == "cattle" else rng.randint(2, 25)} for s in sp]
        rec.update({"eco/eco_rev_product_12m": rng.randrange(300000, 4500000, 50000),
                    "eco/eco_income_sources": "coffee " + pick(L["eco_income_sources"], rng.randint(1, 3), exclude=("other", "coffee")),
                    "eco/eco_share_ag_12m": str(rng.choice([3, 4, 4, 5])), "eco/eco_share_nonag_12m": str(rng.choice([0, 1, 1, 2])),
                    "eco/eco_expenditure_1w": rng.randrange(20000, 150000, 1000),
                    "eco/eco_incuse": pick(L["eco_incuse"], 3), "eco/eco_incuse_after": pick(L["eco_incuse"], 3)})
        if trained:
            rec.update({"exp/exp_training_named": pick(L["exp_training_named"], rng.randint(1, 3), exclude=("none",)),
                        "exp/exp_training_income_up": rng.choice(["yes", "yes", "yes", "no"])})
        else:
            rec["exp/exp_training_named"] = "none"
        rec.update({"out/out_impact_income": str(rng.choice([2, 3, 3, 4, 4, 5]) if trained else rng.choice([0, 1, 2])),
                    "out/out_income_up": rng.choice(["yes", "yes", "no"]) if trained else rng.choice(["yes", "no", "no"]),
                    "out/out_pha_timely_harvest": rng.choice(["yes", "yes", "no"]), "out/out_pha_processing_18h": rng.choice(["yes", "no"]),
                    "out/out_pha_clean_store": rng.choice(["yes", "no", "no"]), "out/out_pha_dry_raised": rng.choice(["yes", "yes", "no"]),
                    "out/out_pha_sort_grade": rng.choice(["yes", "yes", "yes", "no"]),
                    "out/out_impact_food": str(rng.choice([1, 2, 3, 3, 4]))})
        radio = rng.choice(["yes", "yes", "yes", "no"])
        rec.update({"kno/kno_info_source": pick(L["kno_info_source"], rng.randint(1, 2)), "kno/kno_media": radio})
        if radio == "yes":
            rec.update({"kno/kno_media_station": rng.choice(["Open Gate FM", "Elgon FM", "Signal FM", "Step FM"]),
                        "kno/kno_media_heard_youth": rng.choice(["yes", "yes", "no"]),
                        "kno/kno_media_gap": pick(L["kno_media_gap"], rng.randint(1, 4))})
        services = rng.choice([True, False, False])
        if services:
            rec.update({"use/use_paid_service": pick(L["use_paid_service"], rng.randint(1, 3)),
                        "use/use_paid_service_amount": rng.randrange(15000, 120000, 5000)})
        hdds = {code: rng.choice(["yes", "yes", "no"]) for code in ["cereals", "tubers", "vegetables", "fruits", "meat", "eggs",
                                                                    "fish", "legumes", "milk", "oils", "sugar", "condiments"]}
        rec.update({"fsn/fsn_hunger_months": pick(L["fsn_hunger_months"], rng.randint(0, 3)) or "",
                    **{f"fsn/fsn_hdds_{k}": v for k, v in hdds.items()},
                    "fsn/fsn_hdds_score": str(sum(v == "yes" for v in hdds.values())),
                    "fsn/fsn_food_avail": pick(L["fsn_food_avail"], rng.randint(5, 12)),
                    "fsn/fsn_food_source": rng.choice(["own_farm", "market", "both", "both"])})
        if not rec["fsn/fsn_hunger_months"]:
            del rec["fsn/fsn_hunger_months"]
        rec.update({"cls/cls_enum_comment": rng.choice(["Interview at the homestead.", "Coffee store inspected.",
                                                        "Respondent answered from the field.", "Spouse joined for the income section."]),
                    "cls/cls_debrief_rapport": rng.choice(["ease", "ease", "persuasion"]),
                    "cls/cls_debrief_willing": rng.choice(["willingly", "willingly", "reluctantly"]),
                    "cls/cls_debrief_truth": rng.choice(["always", "mostly", "mostly", "sometimes"]),
                    "cls/cls_enum_checked": "yes", "cls/cls_sup_date": (when + timedelta(days=1)).strftime("%Y-%m-%d"),
                    "cls/cls_sup_checked": "yes"})
        recs.append(rec)
    return recs


# ------------------------------------------------------------------ EF2 ------
PROMOTERS = []   # (program_id, sex, name, district) shared between EF2 and CB


def ef2_records():
    L = lists_of("ef2_from_blocks.xlsx")
    recs = []
    base = datetime(2026, 2, 9, 8, 0)
    # 60 interviews 1001..1060; refusals 1008, 1027, 1049; 13 promoters among the 57 consented
    consented_ids = [i for i in range(1001, 1061) if i not in (1008, 1027, 1049)]
    promoter_ids = set(rng.sample(consented_ids, 13))
    farmer_ids = [i for i in consented_ids if i not in promoter_ids]
    # sex plan: promoters 4 F / 9 M; farmers 21 F / 23 M  -> 25 F of 57
    prom_sex = ["female"] * 4 + ["male"] * 9; rng.shuffle(prom_sex)
    farm_sex = ["female"] * 21 + ["male"] * 23; rng.shuffle(farm_sex)
    # registration plan: all promoters + 33 of 44 farmers = 46; female registered 4 + 16 = 20
    farm_reg = {}
    f_ids = [i for i, s in zip(farmer_ids, farm_sex) if s == "female"]
    m_ids = [i for i, s in zip(farmer_ids, farm_sex) if s == "male"]
    for i in rng.sample(f_ids, 16) + rng.sample(m_ids, 17):
        farm_reg[i] = True
    dist_code = {"rulindo": "RUL", "burera": "BUR", "muhanga": "MUH", "gisagara": "GIS", "kayonza": "KAY", "gatsibo": "GAT",
                 "karongi": "KAR", "rubavu": "RUB"}
    used_ids = set()
    pi = fi = 0
    for sub_id in range(1001, 1061):
        when = stamp(base, sub_id, 20)
        rec = meta(sub_id, "vEF2SSV2026090801", when, rng.randint(14, 26))
        adm1 = pick(L["adm1"])
        adm2 = rng.choice([n for n, a1, _, _ in L["adm2"] if a1 == adm1])
        adm3 = rng.choice([n for n, _, a2, _ in L["adm3"] if a2 == adm2])
        rec.update({"adm/adm_enum_id": pick(L["enumerators"]), "adm/adm_mode": "phone",
                    "adm/adm_cati_time_ok": "yes", "adm/adm_cati_battery_ok": rng.choice(["yes"] * 5 + ["no"])})
        if sub_id in (1008, 1027, 1049):
            rec.update({"adm/adm_consent": "no", "adm/adm_adm1": adm1, "adm/adm_adm2": adm2, "adm/adm_adm3": adm3,
                        "adm/adm_consent_decline": rng.choice(["Said she was in the field and could not talk", "Line dropped after the introduction; declined on call-back", ""])})
            if not rec["adm/adm_consent_decline"]:
                del rec["adm/adm_consent_decline"]
            recs.append(rec)
            continue
        is_prom = sub_id in promoter_ids
        sex = prom_sex[pi] if is_prom else farm_sex[fi]
        if is_prom:
            pi += 1
        else:
            fi += 1
        while True:
            pid = f"BXW-{dist_code[adm2]}-{rng.randint(1, 999):04d}"
            if pid not in used_ids:
                used_ids.add(pid); break
        name = person(sex, RW_FAMILY, RW_FIRST_F, RW_FIRST_M)
        if is_prom:
            PROMOTERS.append((pid, sex, name, adm1, adm2))
        registered = is_prom or farm_reg.get(sub_id, False)
        rec.update({"adm/adm_consent": "yes", "adm/adm_consent_undstd": "yes", "adm/adm_eligible": "yes",
                    "adm/adm_adm1": adm1, "adm/adm_adm2": adm2, "adm/adm_adm3": adm3,
                    "rsp/rsp_name": name, "rsp/rsp_sex": sex, "rsp/rsp_age": rng.randint(24, 66),
                    "rsp/rsp_role": "promoter" if is_prom else "farmer",
                    "rsp/rsp_phone1": f"+2507{rng.choice('823')}{rng.randint(1000000, 9999999)}",
                    "rsp/rsp_prior_contact": rng.choice(["yes", "yes", "no"]), "rsp/rsp_program_id": pid,
                    "rsp/rsp_recontact": rng.choice(["yes"] * 5 + ["no"])})
        seen = rng.choice(["yes", "yes", "no"])
        aware = ["bxw_app"] if (registered or rng.random() < 0.5) else rng.choice([["none"], ["chatbot"], ["bxw_app"]])
        rec.update({"kno/kno_problem_seen_12m": seen,
                    "kno/kno_symptoms": pick(L["kno_symptoms"], rng.randint(1, 4)),
                    "kno/kno_tool_aware": " ".join(aware),
                    "kno/kno_shared_symptoms_12m": rng.choice(["yes", "no"]) if seen == "yes" else rng.choice(["yes", "no", "no"]),
                    "kno/kno_shared_control_12m": rng.choice(["yes", "no", "no"])})
        if "bxw_app" in aware:
            rec["kno/kno_tool_functions"] = pick(L["kno_tool_functions"], rng.randint(1, 3))
        rec["exp/exp_registered"] = "yes" if registered else "no"
        visited = registered and rng.random() < 0.85
        if registered:
            rec["exp/exp_reg_place"] = pick(L["exp_reg_place"])
        rec["exp/exp_visited"] = "yes" if visited else "no"
        if visited:
            rec.update({"exp/exp_visit_farms": rng.randint(1, 3), "exp/exp_visit_times": rng.randint(1, 5),
                        "exp/exp_accompanied": rng.choice(["yes", "no"]),
                        "exp/exp_info_received": pick(L["exp_info_received"], rng.randint(2, 5)),
                        "exp/exp_video_shown": rng.choice(["yes", "yes", "no"]),
                        "exp/exp_session_problems": rng.choice(["none", "none", pick(L["exp_session_problems"], rng.randint(1, 2), exclude=("other", "none"))])})
            learned = rng.choice(["none"] + [pick(L["out_new_learned"], rng.randint(1, 3), exclude=("other", "none"))] * 4)
            rec["out/out_new_learned"] = learned
            if learned != "none":
                rec["out/out_practice_control"] = " ".join(rng.sample(learned.split(), rng.randint(1, len(learned.split()))))
        rec["out/out_ability_change"] = str(rng.choice([2, 2, 2, 1]) if visited else rng.choice([1, 1, 2, 0]))
        rec.update({"per/per_conf_advice": str(rng.choice([5, 4, 4, 3, 2])), "per/per_trust_change": str(rng.choice([5, 4, 4, 3, 3, 2])),
                    "per/per_trust_role": str(rng.choice([5, 4, 4, 3])), "per/per_rel_change": str(rng.choice([5, 4, 3, 3]))})
        # adopters: promoters (12 of 13) and most visited farmers -> 32 of 57
        adopter = (is_prom and rng.random() < 0.93) or (visited and not is_prom and rng.random() < 0.72)
        rec["use/use_ever_own"] = "yes" if adopter else "no"
        if adopter:
            rec.update({"use/use_pathway": "self" if is_prom else rng.choice(["promoter", "promoter", "both"]),
                        "use/use_freq": str(rng.choice([7, 6, 5, 5]) if is_prom else rng.choice([4, 3, 3, 2, 2, 5]))})
        rec.update({"cls/cls_enum_comment": rng.choice(["Clear line.", "Call-back after a dropped line.", "Respondent in the field; short answers.", ""]),
                    "cls/cls_resp_comment": rng.choice(["", "", "Asked when the promoter will visit again.", "Wants the app on his own phone."])})
        for k in ("cls/cls_enum_comment", "cls/cls_resp_comment"):
            if not rec[k]:
                del rec[k]
        recs.append(rec)
    return recs


# ------------------------------------------------------------------- CB ------
def cb_records():
    L = lists_of("cb_from_blocks.xlsx")
    recs = []
    base = datetime(2026, 4, 13, 8, 30)
    # 35 interviews 2001..2035; refusal 2019. 13 promoters from EF2 + 21 scaling champions.
    ids = [i for i in range(2001, 2036) if i != 2019]
    prom_slots = set(rng.sample(ids, 13))
    champions_sex = ["female"] * 5 + ["male"] * 16; rng.shuffle(champions_sex)   # + 4 F promoters = 9 F of 34
    trained_plan = {i: True for i in ids}
    for i in rng.sample([i for i in ids if i not in prom_slots], 2):            # two champions never trained
        trained_plan[i] = False
    dist_code = {n: n[:3].upper() for n, *_ in L["adm2"]}
    used = set()
    pi = ci = 0
    promoters = list(PROMOTERS); rng.shuffle(promoters)
    for sub_id in range(2001, 2036):
        when = stamp(base, sub_id, 15)
        rec = meta(sub_id, "vCBSSV2026090801", when, rng.randint(12, 22))
        rec.update({"adm/adm_enum_id": pick(L["enumerators"]), "adm/adm_mode": "phone",
                    "adm/adm_cati_time_ok": "yes", "adm/adm_cati_battery_ok": "yes"})
        if sub_id == 2019:
            adm1 = pick(L["adm1"]); adm2 = rng.choice([n for n, a1, _, _ in L["adm2"] if a1 == adm1])
            rec.update({"adm/adm_consent": "no", "adm/adm_adm1": adm1, "adm/adm_adm2": adm2,
                        "adm/adm_consent_decline": "Travelling; asked not to be called again during planting"})
            recs.append(rec)
            continue
        if sub_id in prom_slots:
            pid, sex, name, adm1, adm2 = promoters[pi]; pi += 1
            role = "promoter"
        else:
            sex = champions_sex[ci]; ci += 1
            adm1 = pick(L["adm1"]); adm2 = rng.choice([n for n, a1, _, _ in L["adm2"] if a1 == adm1])
            while True:
                pid = f"BXW-{dist_code[adm2]}-{rng.randint(1, 999):04d}"
                if pid not in used and pid not in {p[0] for p in PROMOTERS}:
                    used.add(pid); break
            name = person(sex, RW_FAMILY, RW_FIRST_F, RW_FIRST_M)
            role = "champion"
        phone = f"+25078{rng.randint(1000000, 9999999)}"
        rec.update({"adm/adm_consent": "yes", "adm/adm_consent_undstd": "yes", "adm/adm_eligible": "yes",
                    "adm/adm_adm1": adm1, "adm/adm_adm2": adm2,
                    "rsp/rsp_name": name, "rsp/rsp_sex": sex, "rsp/rsp_age": rng.randint(21, 58), "rsp/rsp_role": role,
                    "rsp/rsp_phone1": phone, "rsp/rsp_phone2": phone, "rsp/rsp_program_id": pid})
        trained = trained_plan[sub_id]
        rec["exp/exp_training_named"] = rng.choice(["chatbot", "chatbot bxw_app", "chatbot bxw_app"]) if trained else "none"
        own = trained and rng.random() < 0.94
        others = trained and rng.random() < 0.8
        rec.update({"use/use_ever_own": "yes" if own else "no", "use/use_ever_others": "yes" if others else "no"})
        if own or others:
            rec.update({"use/use_count_band": str(rng.choice([1, 2, 2, 3, 3, 4])),
                        "use/use_freq": str(rng.choice([7, 6, 5, 5, 5, 4, 3, 2]))})
        rec["use/use_barrier_service"] = rng.choice(["none", "bundles", "bundles crash", "training", "no_list", "bundles training"])
        rec.update({"out/out_ability_change": str(rng.choice([2, 2, 2, 1])) if trained else "1",
                    "out/out_practice_prevent": pick(L["out_practice_prevent"], rng.randint(1, 3), exclude=("other", "none")) if trained else "none",
                    "out/out_practice_control": pick(L["out_practice_control"], rng.randint(1, 3), exclude=("other", "none")) if trained else "none",
                    "out/out_timeliness": str(rng.choice([2, 2, 1, 1, 0])) if trained else "0",
                    "out/out_impact_production": str(rng.choice([3, 4, 4, 5])), "out/out_impact_nutrition": str(rng.choice([2, 3, 3, 4])),
                    "out/out_impact_income": str(rng.choice([3, 3, 4, 4, 5])),
                    "per/per_ease": str(rng.choice([4, 4, 3, 3, 2])),
                    "cls/cls_incentive_confirm": "yes"})
        c = rng.choice(["", "", "Voucher number confirmed twice.", "Asked for more training on the chatbot."])
        if c:
            rec["cls/cls_enum_comment"] = c
        recs.append(rec)
    return recs


# ------------------------------------------------------------- SQL output ----
ASSETS = [  # asset_uid, survey_code, title, project_id, file, form_version
    ("aTRACERIIssv000000000001", "TR2", "Tracer II — livelihoods follow-up (built from SSV blocks)", "OLAM-LI", "tracer_ii_submissions.json"),
    ("aEF2ssv00000000000000002", "EF2", "ICT4BXW Endline Farmer Survey (built from SSV blocks)", "BXW-APP", "ef2_submissions.json"),
    ("aCBssv000000000000000003", "CB", "ICT4BXW Chatbot User Survey (built from SSV blocks)", "BXW-CHAT", "cb_submissions.json"),
]

HEADER = """-- =============================================================================
-- Worked dataset: three block-built questionnaires, {n} interviews, one program
-- hierarchy, targets and admin metrics — generated by generate_worked_dataset.py
-- (do not edit; regenerate).
--
-- Run from the repository root against a database with schema.sql, views.sql
-- and org_schema.sql applied:
--
--   psql "$PG_DSN" -f library/examples/worked_dataset/worked_dataset_load.sql
--
-- then read the numbers with worked_dataset_queries.sql. Idempotent.
-- =============================================================================
\\set ON_ERROR_STOP on

INSERT INTO org.program (program_id, name, description) VALUES
  ('E4D', 'GIZ Employment for Development', 'Livelihoods programme in eastern Uganda; Tracer II is one of its follow-up surveys'),
  ('BXW', 'ICT4BXW — digital tools against banana Xanthomonas wilt', 'Rwanda: the BXW App used by farmer promoters, then a WhatsApp chatbot pilot')
ON CONFLICT (program_id) DO NOTHING;
INSERT INTO org.project (project_id, program_id, name, start_year, end_year, description) VALUES
  ('OLAM-LI',  'E4D', 'IITA–Olam livelihoods improvement (Sironko & Bulambuli)', 2023, 2026, 'Coffee GAP, youth farm services, nutrition crops'),
  ('BXW-APP',  'BXW', 'BXW App scaling with farmer promoters',                 2019, 2026, 'Endline farmer survey EF2'),
  ('BXW-CHAT', 'BXW', 'WhatsApp chatbot pilot with scaling champions',         2025, 2026, 'Chatbot user survey CB')
ON CONFLICT (project_id) DO NOTHING;

"""

TARGETS = """
-- targets chosen so that every status appears on the dashboard
INSERT INTO org.kpi_target (kpi_id, level, entity_id, year, target) VALUES
  ('KPI 6',  'project',     'OLAM-LI',  2026,  28),   -- actual 30   -> on_track
  ('KPI 6',  'program',     'BXW',      2026,  72),   -- actual 65   -> at_risk  (90 %)
  ('KPI 6',  'institution', '*',        2026, 100),   -- actual 95   -> at_risk  (95 %)
  ('KPI 6a', 'project',     'BXW-APP',  2026,  50),   -- actual 43.5 -> at_risk  (87 %)
  ('KPI 6a', 'institution', '*',        2026,  40),   -- actual 44.2 -> on_track
  ('KPI 12', 'project',     'BXW-CHAT', 2026,  40),   -- actual 30   -> off_track (75 %)
  ('KPI 12', 'program',     'BXW',      2026,  55),   -- actual 45   -> at_risk  (82 %)
  ('KPI 1',  'institution', '*',        2026,   8),   -- admin: 6    -> off_track
  ('KPI 4a', 'institution', '*',        2026,  50)    -- admin: 53.8 -> on_track
ON CONFLICT (kpi_id, level, entity_id, year) DO UPDATE SET target = EXCLUDED.target;

-- administrative KPI records so the two programs are not survey-only
INSERT INTO org.admin_metrics (kpi_id, program_id, project_id, year, numerator, denominator, note) VALUES
  ('KPI 1',  'E4D', NULL, 2026, 2, NULL, 'worked dataset'),
  ('KPI 1',  'BXW', NULL, 2026, 4, NULL, 'worked dataset'),
  ('KPI 4',  'E4D', NULL, 2026, 5, NULL, 'worked dataset'),
  ('KPI 4',  'BXW', NULL, 2026, 8, NULL, 'worked dataset'),
  ('KPI 4a', 'E4D', NULL, 2026, 2, 5,    'female / enrolled'),
  ('KPI 4a', 'BXW', NULL, 2026, 5, 8,    'female / enrolled'),
  ('KPI 13', 'E4D', NULL, 2026, 3, NULL, 'worked dataset'),
  ('KPI 13', 'BXW', NULL, 2026, 2, NULL, 'worked dataset'),
  ('KPI 15', 'BXW', NULL, 2026, 1, NULL, 'worked dataset'),
  ('KPI 17', 'E4D', NULL, 2026, 4, NULL, 'worked dataset'),
  ('KPI 17', 'BXW', NULL, 2026, 2, NULL, 'worked dataset')
ON CONFLICT DO NOTHING;

-- the crosswalk as data, for the drift check
TRUNCATE ssv.crosswalk;
\\copy ssv.crosswalk FROM 'crosswalk.csv' CSV HEADER
"""


def main():
    datasets = [tracer_records(), ef2_records(), cb_records()]
    total = sum(len(d) for d in datasets)
    sql = [HEADER.format(n=total)]
    for (uid, code, title, project, fname), recs in zip(ASSETS, datasets):
        json.dump(recs, open(os.path.join(OUT, fname), "w"), indent=1, ensure_ascii=False)
        sql.append(f"INSERT INTO kobo.asset (asset_uid, survey_code, title, vocab_version, project_id) VALUES\n"
                   f"  ('{uid}', '{code}', '{title}', '1.2', '{project}')\n"
                   f"ON CONFLICT (asset_uid) DO UPDATE SET project_id = EXCLUDED.project_id, title = EXCLUDED.title;\n")
        sql.append(f"-- {code}: {len(recs)} submissions ({fname})\nINSERT INTO kobo.submission (asset_uid, sub_id, data) VALUES")
        rows = []
        for r in recs:
            body = json.dumps(r, ensure_ascii=False, separators=(",", ":"))
            rows.append(f"  ('{uid}', {r['_id']}, $j${body}$j$::jsonb)")
        sql.append(",\n".join(rows) + "\nON CONFLICT (asset_uid, sub_id) DO UPDATE SET data = EXCLUDED.data, fetched_at = now();\n")
        n_ref = sum(1 for r in recs if r.get("adm/adm_consent") == "no")
        print(f"{code}: {len(recs)} submissions, {n_ref} refusals -> {fname}")
    sql.append(TARGETS)
    open(os.path.join(OUT, "worked_dataset_load.sql"), "w").write("\n".join(sql))
    print(f"written worked_dataset_load.sql ({total} submissions)")


if __name__ == "__main__":
    main()
