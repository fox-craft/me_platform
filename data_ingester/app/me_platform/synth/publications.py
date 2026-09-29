#!/usr/bin/env python3
"""Synthetic corpus for the Research Outputs PoC.

20 fictional scientists in the four demonstration programs (DEX, CSC, LVC, RES),
each assigned to one to three projects with dates, publishing 3-15 papers a
year over 2021-2025, many co-authored across scientists and programs. Records
are written in an approximation of the Web of Science Expanded API record
shape and carry the name defects the design note lists, so the matcher is
tested rather than merely run. An answer key records the truth.

Engineered properties (deterministic, seed 7):
  * ORCID on 12 of 20 staff; present on ~80 % of their author positions.
  * Reprint-author e-mail on ~25 % of IITA positions.
  * Name defects on IITA positions: initials-only (15 %), swapped
    surname/given order for two scientists (50 % of theirs), a transliteration
    variant for one (30 % of hers), a double surname truncated to its first
    part (25 % of his), compound given names abbreviated both ways.
  * A homonym pair: Adebayo, Adewale (DEX, Ibadan) and Adebayo, Aisha (RES,
    Kampala), neither with an ORCID.
  * One leaver (employed to 2023-12-31) with IITA-affiliated papers in 2024-25;
    one joiner (from 2022-07-01); one program transfer (CSC -> LVC, 2023-07-01).
  * Four nationally recruited staff (count in KPI 1, not in KPI 2's denominator).
  * A visiting PhD student with an IITA address on 8 papers who is not staff.
  * 3 % of IITA author positions carry a university address instead (the
    paper is still retrieved through its other IITA author); four papers whose
    only IITA author lost the affiliation are NOT in the corpus at all — the
    limit reconciliation cannot see.
  * 26 journals; 5 with JIF > 10; two ESCI journals without a JIF before 2023;
    doc types Article 90 %, Review 7 %, Letter/Editorial 3 % (not counted).

Outputs (data/):
  staff.csv, staff_assignment.csv, journal_metric.csv, records.json,
  answer_key.csv, load_synthetic.sql (psql script: everything above)
"""
import csv
import json
import os
import random
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
# seam (me_platform): outputs go to seed/publications (loaded by make seed-publications)
OUT = os.path.join(os.environ.get("ME_SEED_DIR", os.path.join(HERE, "..", "..", "seed")), "publications")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)
YEARS = [2021, 2022, 2023, 2024, 2025]

# ------------------------------------------------------------------ people --
# staff_id, surname, given names, sex, IRS, station, from, to, orcid?, program, projects, note
STAFF = [
    ("S01", "Okonkwo",    "Chidi Adaeze",        "female", True,  "Ibadan",   "2016-03-01", None,         True,  "DEX", ["DEX-01", "DEX-03"], ""),
    ("S02", "Tonnang",    "Henri E. Z.",         "male",   True,  "Nairobi",  "2014-09-01", None,         True,  "DEX", ["DEX-02"], "initials-only defect"),
    ("S03", "Adebayo",    "Adewale",             "male",   True,  "Ibadan",   "2018-01-15", None,         False, "DEX", ["DEX-01", "DEX-04"], "homonym A"),
    ("S04", "Mukamana",   "Marie Claire",        "female", True,  "Kigali",   "2019-06-01", None,         True,  "DEX", ["DEX-02", "DEX-03"], "compound given name; transliteration defect"),
    ("S05", "Habimana",   "Jean Bosco",          "male",   False, "Kigali",   "2017-02-01", None,         False, "DEX", ["DEX-02"], "NRS; compound given name"),
    ("S06", "Van der Berg", "Pieter",            "male",   True,  "Nairobi",  "2012-05-01", None,         True,  "CSC", ["CSC-01", "CSC-02"], "particle surname"),
    ("S07", "Nakato",     "Grace",               "female", True,  "Kampala",  "2015-08-01", "2023-12-31", True,  "CSC", ["CSC-01"], "leaver"),
    ("S08", "Wamalwa",    "Mark",                "male",   True,  "Nairobi",  "2020-01-01", None,         False, "CSC", ["CSC-03"], "transfers to LVC 2023-07-01"),
    ("S09", "Bello-Gonzalez", "Maria Ines",      "female", True,  "Ibadan",   "2013-10-01", None,         True,  "CSC", ["CSC-02", "CSC-04"], "hyphenated surname"),
    ("S10", "Kiptoo",     "Emmanuel",            "male",   False, "Nairobi",  "2018-04-01", None,         False, "CSC", ["CSC-03"], "NRS"),
    ("S11", "Oluwaseun",  "Adebayo",             "male",   True,  "Ibadan",   "2017-07-01", None,         True,  "LVC", ["LVC-01", "LVC-04"], "order-swap defect (WoS writes Adebayo, Oluwaseun)"),
    ("S12", "Nandudu",    "Rebecca",             "female", True,  "Kampala",  "2022-07-01", None,         True,  "LVC", ["LVC-02"], "joiner"),
    ("S13", "Zhang",      "Wei",                 "male",   True,  "Nairobi",  "2016-01-01", None,         True,  "LVC", ["LVC-03"], "order-swap defect (Wei, Zhang)"),
    ("S14", "Mutuyimana", "Rachel",              "female", False, "Kigali",   "2019-09-01", None,         False, "LVC", ["LVC-04", "LVC-05"], "NRS"),
    ("S15", "Sikubwabo",  "Emmanuel",            "male",   True,  "Kigali",   "2011-11-01", None,         True,  "LVC", ["LVC-01", "LVC-03"], ""),
    ("S16", "Adebayo",    "Aisha",               "female", True,  "Kampala",  "2019-03-01", None,         False, "RES", ["RES-01", "RES-04"], "homonym B"),
    ("S17", "Ndayambaje", "Theoneste",           "male",   True,  "Kigali",   "2014-06-01", None,         True,  "RES", ["RES-02"], ""),
    ("S18", "Owusu-Ansah", "Kwame",              "male",   True,  "Ibadan",   "2015-01-01", None,         False, "RES", ["RES-03"], "hyphenated surname, no ORCID"),
    ("S19", "Nabwire",    "Florence",            "female", True,  "Kampala",  "2020-10-01", None,         True,  "RES", ["RES-01", "RES-03"], ""),
    ("S20", "Ntawukuriryayo", "Innocent",        "male",   False, "Kigali",   "2016-08-01", None,         False, "RES", ["RES-02", "RES-04"], "NRS"),
]
STUDENT = ("Mensah", "Kofi", "Ibadan")             # visiting PhD student, IITA address, not staff
STATION_ADDR = {
    "Ibadan":  ("Int Inst Trop Agr, PMB 5320, Oyo Rd, Ibadan, Nigeria", "Ibadan", "Nigeria"),
    "Nairobi": ("Int Inst Trop Agr, ICIPE Campus, Kasarani, Nairobi, Kenya", "Nairobi", "Kenya"),
    "Kigali":  ("IITA Rwanda, KG 563 St, Kigali, Rwanda", "Kigali", "Rwanda"),
    "Kampala": ("Int Inst Trop Agr, Plot 15 Naguru E Rd, Kampala, Uganda", "Kampala", "Uganda"),
}
IITA_ORG = [{"content": "Int Inst Trop Agr"}, {"content": "IITA"}, {"pref": "Y", "content": "International Institute of Tropical Agriculture (IITA)"}]
EXT_ORGS = [
    ("Univ Ibadan, Dept Agron, Ibadan, Nigeria", "Ibadan", "Nigeria", "University of Ibadan"),
    ("Univ Nairobi, Fac Agr, Nairobi, Kenya", "Nairobi", "Kenya", "University of Nairobi"),
    ("Wageningen Univ, Plant Prod Syst, Wageningen, Netherlands", "Wageningen", "Netherlands", "Wageningen University & Research"),
    ("Makerere Univ, Kampala, Uganda", "Kampala", "Uganda", "Makerere University"),
    ("Univ Rwanda, Coll Agr, Musanze, Rwanda", "Musanze", "Rwanda", "University of Rwanda"),
    ("CIMMYT, Texcoco, Mexico", "Texcoco", "Mexico", "CIMMYT"),
    ("Univ Hohenheim, Stuttgart, Germany", "Stuttgart", "Germany", "University of Hohenheim"),
    ("Rothamsted Res, Harpenden, England", "Harpenden", "England", "Rothamsted Research"),
    ("ICIPE, Nairobi, Kenya", "Nairobi", "Kenya", "International Centre of Insect Physiology & Ecology (icipe)"),
    ("Univ Ghana, Legon, Ghana", "Accra", "Ghana", "University of Ghana"),
]
EXT_SURNAMES = ["Smith", "Mueller", "Garcia", "Kamau", "Okafor", "Nakamura", "Dubois", "Osei", "Kimani", "Abubakar", "Silva",
                "Johansson", "Mwangi", "Chen", "Rossi", "Nyirenda", "Patel", "Anderson", "Diallo", "Moreau", "Banda", "Ochieng"]
EXT_GIVEN = ["A.", "J. M.", "L.", "R. K.", "P.", "S.", "T. O.", "M.", "D.", "E. A.", "F.", "H.", "K.", "N."]

# ---------------------------------------------------------------- journals --
# name, issn, eissn, indices, JIF by year (None = no JIF that year), category
JOURNALS = [
    ("Nature Food", "2662-1355", None, ["WOS.SCI"], {2021: 20.4, 2022: 21.9, 2023: 23.6, 2024: 22.8, 2025: 23.1}, "Food Science & Technology"),
    ("Nature Communications", "2041-1723", None, ["WOS.SCI"], {2021: 17.7, 2022: 16.6, 2023: 14.7, 2024: 14.7, 2025: 15.0}, "Multidisciplinary Sciences"),
    ("Global Change Biology", "1354-1013", "1365-2486", ["WOS.SCI"], {2021: 13.2, 2022: 11.6, 2023: 10.8, 2024: 11.2, 2025: 10.9}, "Ecology"),
    ("Trends in Plant Science", "1360-1385", "1878-4372", ["WOS.SCI"], {2021: 22.5, 2022: 20.5, 2023: 17.3, 2024: 18.1, 2025: 17.9}, "Plant Sciences"),
    ("Nature Plants", "2055-0278", None, ["WOS.SCI"], {2021: 17.4, 2022: 18.0, 2023: 15.8, 2024: 16.2, 2025: 16.0}, "Plant Sciences"),
    ("PNAS", "0027-8424", "1091-6490", ["WOS.SCI"], {2021: 12.8, 2022: 11.1, 2023: 9.4, 2024: 9.1, 2025: 9.3}, "Multidisciplinary Sciences"),  # crosses the 10 line
    ("Agricultural Systems", "0308-521X", "1873-2267", ["WOS.SCI"], {2021: 6.8, 2022: 6.6, 2023: 6.6, 2024: 6.7, 2025: 6.9}, "Agriculture, Multidisciplinary"),
    ("Food Security", "1876-4517", "1876-4525", ["WOS.SCI", "WOS.SSCI"], {2021: 6.4, 2022: 6.9, 2023: 6.4, 2024: 6.6, 2025: 6.8}, "Food Science & Technology"),
    ("Field Crops Research", "0378-4290", "1872-6852", ["WOS.SCI"], {2021: 6.1, 2022: 5.8, 2023: 5.8, 2024: 5.9, 2025: 6.0}, "Agronomy"),
    ("Plant Disease", "0191-2917", "1943-7692", ["WOS.SCI"], {2021: 4.5, 2022: 4.4, 2023: 4.4, 2024: 4.5, 2025: 4.6}, "Plant Sciences"),
    ("Agronomy for Sustainable Development", "1774-0746", "1773-0155", ["WOS.SCI"], {2021: 6.7, 2022: 7.0, 2023: 6.8, 2024: 6.9, 2025: 7.1}, "Agronomy"),
    ("Scientific Reports", "2045-2322", None, ["WOS.SCI"], {2021: 4.4, 2022: 4.6, 2023: 3.8, 2024: 3.9, 2025: 3.9}, "Multidisciplinary Sciences"),
    ("Frontiers in Plant Science", "1664-462X", None, ["WOS.SCI"], {2021: 6.6, 2022: 5.6, 2023: 4.1, 2024: 4.3, 2025: 4.4}, "Plant Sciences"),
    ("World Development", "0305-750X", "1873-5991", ["WOS.SSCI"], {2021: 6.6, 2022: 6.9, 2023: 5.4, 2024: 5.6, 2025: 5.8}, "Development Studies"),
    ("Food Policy", "0306-9192", "1873-5657", ["WOS.SSCI"], {2021: 6.1, 2022: 6.8, 2023: 6.4, 2024: 6.5, 2025: 6.7}, "Economics"),
    ("Journal of Rural Studies", "0743-0167", "1873-1392", ["WOS.SSCI"], {2021: 5.2, 2022: 5.1, 2023: 5.1, 2024: 5.3, 2025: 5.4}, "Geography"),
    ("Land Degradation & Development", "1085-3278", "1099-145X", ["WOS.SCI"], {2021: 4.4, 2022: 4.7, 2023: 3.6, 2024: 3.7, 2025: 3.8}, "Environmental Sciences"),
    ("Climate Risk Management", "2212-0963", None, ["WOS.SCI"], {2021: 4.9, 2022: 4.6, 2023: 4.1, 2024: 4.2, 2025: 4.3}, "Meteorology & Atmospheric Sciences"),
    ("Computers and Electronics in Agriculture", "0168-1699", "1872-7107", ["WOS.SCI"], {2021: 6.8, 2022: 8.3, 2023: 7.7, 2024: 8.0, 2025: 8.2}, "Agriculture, Multidisciplinary"),
    ("Information Technology for Development", "0268-1102", "1554-0170", ["WOS.SSCI"], {2021: 3.2, 2022: 3.7, 2023: 3.4, 2024: 3.5, 2025: 3.6}, "Information Science & Library Science"),
    ("Sustainability", "2071-1050", None, ["WOS.SCI", "WOS.SSCI"], {2021: 3.9, 2022: 3.9, 2023: 3.3, 2024: 3.3, 2025: 3.4}, "Environmental Sciences"),
    ("African Journal of Agricultural and Resource Economics", "1993-3738", None, ["WOS.ESCI"], {2021: None, 2022: None, 2023: 0.9, 2024: 1.0, 2025: 1.1}, "Agricultural Economics & Policy"),
    ("Journal of Agricultural Extension", "1119-944X", "2408-6851", ["WOS.ESCI"], {2021: None, 2022: None, 2023: 0.6, 2024: 0.7, 2025: 0.7}, "Agriculture, Multidisciplinary"),
    ("Agriculture & Food Security", "2048-7010", None, ["WOS.ESCI"], {2021: None, 2022: None, 2023: None, 2024: None, 2025: None}, "Food Science & Technology"),  # never gets a JIF
    ("Outlook on Agriculture", "0030-7270", "2043-6866", ["WOS.SCI"], {2021: 2.6, 2022: 3.1, 2023: 2.5, 2024: 2.6, 2025: 2.7}, "Agriculture, Multidisciplinary"),
    ("Experimental Agriculture", "0014-4797", "1469-4441", ["WOS.SCI"], {2021: 1.6, 2022: 1.6, 2023: 1.5, 2024: 1.6, 2025: 1.6}, "Agronomy"),
]
J_HIGH = [j for j in JOURNALS if any((v or 0) > 10 for v in j[4].values())]
J_ESCI = [j for j in JOURNALS if "WOS.ESCI" in j[3]]
J_MID = [j for j in JOURNALS if j not in J_HIGH and j not in J_ESCI]

TOPICS = {
    "DEX": ["digital advisory uptake", "smartphone-based disease diagnosis", "farmer promoter networks", "chatbot extension services", "ICT decision support tools"],
    "CSC": ["coffee stumping and rejuvenation", "shade tree integration", "fertilizer response in Arabica", "climate-smart coffee agronomy", "farmer business models"],
    "LVC": ["decent employment in agri-food chains", "youth agripreneurship", "post-harvest service markets", "income diversification", "green jobs"],
    "RES": ["land restoration in refugee settlements", "agroforestry carbon sinks", "degraded land recovery", "household energy transition", "soil organic carbon"],
}
TITLE_TPL = ["{t}: evidence from {c}", "Drivers of {t} among smallholders in {c}", "Assessing {t} in {c}: a mixed-methods study",
             "{T} and household welfare in {c}", "Scaling {t}: lessons from {c}", "Gendered outcomes of {t} in {c}",
             "A decision-support approach to {t} in {c}", "Long-term effects of {t} on yields in {c}", "{T} under climate variability in {c}"]
COUNTRIES = ["Nigeria", "Kenya", "Rwanda", "Uganda", "Tanzania", "Ghana", "Malawi", "East Africa", "West Africa"]


def d(s):
    return date.fromisoformat(s) if s else None


def initials_of(given):
    return "".join(w[0] for w in given.replace(".", " ").replace("-", " ").split())


def staff_email(s):
    """first-name.surname@cgiar.org — unique per person, as a real directory is."""
    first = s[2].split()[0].replace(".", "").lower()
    return f"{first}.{s[1].lower().replace(' ', '').replace('-', '')}@cgiar.org"


def wos_standard(surname, given):
    return f"{surname.replace('-', '')}, {initials_of(given)}"


# ------------------------------------------------------------ assignments ---
def assignments():
    rows = []
    for sid, sur, giv, sex, irs, st, frm, to, has_orcid, prog, projects, note in STAFF:
        share = round(1.0 / len(projects), 2)
        for pj in projects:
            rows.append((sid, prog, pj, frm, to, share))
    # S08 transfers CSC-03 -> LVC-03 on 2023-07-01
    rows = [r for r in rows if r[0] != "S08"]
    rows.append(("S08", "CSC", "CSC-03", "2020-01-01", "2023-06-30", 1.0))
    rows.append(("S08", "LVC", "LVC-03", "2023-07-01", None, 1.0))
    return rows


ASSIGN = assignments()


def program_of(sid, year):
    mid = date(year, 7, 1)
    for r in ASSIGN:
        if r[0] == sid and d(r[3]) <= mid <= (d(r[4]) or date(9999, 12, 31)):
            return r[1]
    return next(s[9] for s in STAFF if s[0] == sid)


# ---------------------------------------------------------------- papers ----
def paper_plan():
    """(year, [staff ids]) for each paper: every scientist gets 3-15 papers a
    year; papers are shared so that the corpus has ~500 distinct papers."""
    by_id = {s[0]: s for s in STAFF}
    plan = []
    for y in YEARS:
        quota = {}
        for s in STAFF:
            sid, frm, to = s[0], d(s[6]), d(s[7])
            active = frm.year <= y and (to is None or to.year >= y or (to.year == y - 1 and False))
            if sid == "S12" and y < 2022:
                active = False
            if sid == "S07" and y > 2023:
                active = True          # leaver keeps publishing with IITA affiliation (2024-25: 3 and 2 papers)
            if active:
                n = rng.randint(3, 15)
                if sid == "S07" and y > 2023:
                    n = {2024: 3, 2025: 2}[y]
                if sid == "S12" and y == 2022:
                    n = rng.randint(2, 6)
                quota[sid] = n
        while any(v > 0 for v in quota.values()):
            lead = rng.choice([k for k, v in quota.items() if v > 0])
            authors = [lead]
            k = rng.choice([0, 0, 1, 1, 1, 2, 3])
            pool = [s for s, v in quota.items() if v > 0 and s != lead]
            same = [s for s in pool if program_of(s, y) == program_of(lead, y)]
            other = [s for s in pool if s not in same]
            for _ in range(k):
                src = same if (same and rng.random() < 0.7) else (other or same)
                if not src:
                    break
                pick = rng.choice(src)
                if pick not in authors:
                    authors.append(pick)
                    src.remove(pick)
            for a in authors:
                quota[a] -= 1
            plan.append((y, authors))
    return plan


def choose_journal(prog, authors):
    r = rng.random()
    if r < 0.09:
        return rng.choice(J_HIGH)
    if r < 0.19:
        return rng.choice(J_ESCI)
    return rng.choice(J_MID)


def make_title(prog):
    t = rng.choice(TOPICS[prog])
    return rng.choice(TITLE_TPL).format(t=t, T=t[0].upper() + t[1:], c=rng.choice(COUNTRIES))


# ------------------------------------------------------ name presentation ---
def present(staff, year, defects):
    """How this staff member's name appears on this paper. Returns
    (wos_standard, full_name, defect_label)."""
    sid, sur, giv = staff[0], staff[1], staff[2]
    r = rng.random()
    if sid in ("S11", "S13") and r < 0.5:                 # order swap: given name treated as surname
        defects.append("order_swapped")
        return wos_standard(giv, sur), f"{giv}, {sur}", "order_swapped"
    if sid == "S18" and r < 0.25:                         # double surname truncated to its first part
        defects.append("surname_truncated")
        return "Owusu, K", "Owusu, Kwame", "surname_truncated"
    if sid == "S04" and r < 0.3:                          # transliteration variant
        defects.append("translit")
        return "Mukamanna, MC", "Mukamanna, Marie Claire", "translit"
    if r < 0.15:                                          # initials only
        defects.append("initials_only")
        return wos_standard(sur, giv), wos_standard(sur, giv), "initials_only"
    if giv.count(" ") >= 1 and not giv.strip().endswith(".") and rng.random() < 0.4:
        first = giv.split()[0]                            # compound given name abbreviated to first name
        return wos_standard(sur, giv), f"{sur}, {first}", "compound_first_only"
    return wos_standard(sur, giv), f"{sur}, {giv}", "clean"


def build_corpus():
    plan = paper_plan()
    by_id = {s[0]: s for s in STAFF}
    orcid = {s[0]: f"0000-000{i % 10}-{1000 + i * 37:04d}-{(i * 91) % 10000:04d}" for i, s in enumerate(STAFF, 1) if s[8]}
    rid = {"S02": "K-1207-2015", "S06": "B-3311-2012", "S15": "C-4488-2013"}
    records, key, lost = [], [], []
    student_papers = set(rng.sample(range(len(plan)), 8))
    lost_candidates = [i for i, (y, a) in enumerate(plan) if len(a) == 1]
    lost_set = set(rng.sample(lost_candidates, 4))
    seq_uid = 0
    for i, (year, authors) in enumerate(plan):
        if i in lost_set:                      # only IITA author lost the affiliation -> never retrieved
            lost.append((year, authors[0]))
            continue
        seq_uid += 1
        uid = f"WOS:0009{seq_uid:08d}"
        lead_prog = program_of(authors[0], year)
        journal = choose_journal(lead_prog, authors)
        jname, issn, eissn, editions, jifs, cat = journal
        doc_type = rng.choices(["Article", "Review", "Letter", "Editorial Material"], [90, 7, 2, 1])[0]
        names, addresses, akey = [], [], []
        addr_by_key = {}

        def addr_for(full, city, country, orgs):
            k = full
            if k not in addr_by_key:
                addr_by_key[k] = {"address_spec": {"addr_no": len(addr_by_key) + 1, "full_address": full, "city": city,
                                                   "country": country, "organizations": {"organization": orgs}}, "names": {"name": []}}
                addresses.append(addr_by_key[k])
            return addr_by_key[k]
        seq = 0
        # IITA staff authors
        for a in authors:
            s = by_id[a]
            seq += 1
            defects = []
            ws, full, defect = present(s, year, defects)
            full_addr, city, country = STATION_ADDR[s[5]]
            missing_aff = rng.random() < 0.03 and len(authors) > 1
            if missing_aff:
                ext = rng.choice(EXT_ORGS)
                ad = addr_for(ext[0], ext[1], ext[2], [{"content": ext[0].split(",")[0]}, {"pref": "Y", "content": ext[3]}])
                defect = "affiliation_missing"
            else:
                ad = addr_for(full_addr, city, country, IITA_ORG)
            n = {"seq_no": seq, "role": "author", "wos_standard": ws, "full_name": full, "display_name": full,
                 "addr_no": str(ad["address_spec"]["addr_no"]), "daisng_id": str(30000000 + int(a[1:]) * 7919)}
            if a in orcid and rng.random() < 0.8:
                n["orcid_id"] = orcid[a]
            if a in rid and rng.random() < 0.6:
                n["r_id"] = rid[a]
            if seq == 1 and rng.random() < 0.25:
                n["email_addr"] = staff_email(s)
                n["reprint"] = "Y"
            names.append(n)
            ad["names"]["name"].append({"seq_no": seq, "role": "author", "full_name": full})
            akey.append((uid, seq, a, defect))
        # visiting student
        if i in student_papers:
            seq += 1
            full_addr, city, country = STATION_ADDR[STUDENT[2]]
            ad = addr_for(full_addr, city, country, IITA_ORG)
            full = f"{STUDENT[0]}, {STUDENT[1]}"
            names.append({"seq_no": seq, "role": "author", "wos_standard": wos_standard(*STUDENT[:2]), "full_name": full,
                          "display_name": full, "addr_no": str(ad["address_spec"]["addr_no"])})
            ad["names"]["name"].append({"seq_no": seq, "role": "author", "full_name": full})
            akey.append((uid, seq, None, "not_staff"))
        # external co-authors
        for _ in range(rng.randint(1, 5)):
            seq += 1
            ext = rng.choice(EXT_ORGS)
            sur, giv = rng.choice(EXT_SURNAMES), rng.choice(EXT_GIVEN)
            ad = addr_for(ext[0], ext[1], ext[2], [{"content": ext[0].split(",")[0]}, {"pref": "Y", "content": ext[3]}])
            full = f"{sur}, {giv}"
            names.append({"seq_no": seq, "role": "author", "wos_standard": wos_standard(sur, giv), "full_name": full,
                          "display_name": full, "addr_no": str(ad["address_spec"]["addr_no"])})
            ad["names"]["name"].append({"seq_no": seq, "role": "author", "full_name": full})
        rng.shuffle(names)                     # author order is not staff-first in reality
        order = {n["seq_no"]: k + 1 for k, n in enumerate(names)}
        for n in names:
            n["seq_no"] = order[n["seq_no"]]
        for ad in addresses:
            for n in ad["names"]["name"]:
                n["seq_no"] = order[n["seq_no"]]
        akey = [(u, order[q], a, dfc) for (u, q, a, dfc) in akey]
        ids = [{"type": "doi", "value": f"10.5555/poc.{year}.{seq_uid:04d}"}, {"type": "issn", "value": issn}]
        if eissn:
            ids.append({"type": "eissn", "value": eissn})
        early = year - 1 if rng.random() < 0.2 else None
        rec = {
            "UID": uid,
            "static_data": {
                "summary": {
                    "EWUID": {"edition": [{"value": e} for e in editions]},
                    "pub_info": {"pubtype": "Journal", "pubyear": year, "vol": str(rng.randint(10, 80)), "issue": str(rng.randint(1, 12)),
                                 **({"early_access_year": early} if early else {})},
                    "titles": {"title": [{"type": "source", "content": jname}, {"type": "item", "content": make_title(lead_prog)}]},
                    "names": {"count": len(names), "name": names},
                    "doctypes": {"doctype": [doc_type]},
                },
                "fullrecord_metadata": {"addresses": {"count": len(addresses), "address_name": addresses}},
            },
            "dynamic_data": {"cluster_related": {"identifiers": {"identifier": ids}}},
        }
        records.append(rec)
        key.extend(akey)
    return records, key, lost, orcid, rid


def main():
    records, key, lost, orcid, rid = build_corpus()
    json.dump(records, open(os.path.join(OUT, "records.json"), "w"), indent=1)
    with open(os.path.join(OUT, "staff.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["staff_id", "surname", "given_names", "sex", "is_irs", "station", "employed_from", "employed_to", "orcid", "researcher_id", "emails"])
        for s in STAFF:
            w.writerow([s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7] or "", orcid.get(s[0], ""), rid.get(s[0], ""), "{" + staff_email(s) + "}"])
    with open(os.path.join(OUT, "staff_assignment.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["staff_id", "program_id", "project_id", "from_date", "to_date", "fte"])
        for r in ASSIGN:
            w.writerow([r[0], r[1], r[2], r[3], r[4] or "", r[5]])
    with open(os.path.join(OUT, "journal_metric.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["issn", "jcr_year", "journal", "jif", "quartile", "category"])
        for jname, issn, eissn, ed, jifs, cat in JOURNALS:
            for y, v in jifs.items():
                if v is not None:
                    q = "Q1" if v >= 6 else "Q2" if v >= 3.5 else "Q3" if v >= 1.5 else "Q4"
                    w.writerow([issn, y, jname, v, q, cat])
    with open(os.path.join(OUT, "answer_key.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["wos_uid", "seq", "staff_id", "defect"])
        for u, q, a, dfc in key:
            w.writerow([u, q, a or "", dfc])
    # load script: hierarchy is assumed (org_schema + demo programs); we insert the programs/projects we need with DO NOTHING
    from collections import Counter
    sql = ["-- generated by generate_synthetic.py — run from research-outputs-poc/ after pub_schema.sql", "\\set ON_ERROR_STOP on",
           "INSERT INTO org.program (program_id, name) VALUES ('DEX','Digital Extension'),('CSC','Climate-Smart Coffee'),('LVC','Livelihoods & Value Chains'),('RES','Restoration & Resilience') ON CONFLICT DO NOTHING;"]
    projects = [("DEX-01", "DEX", "BXW Advisory Rollout", 2020, 2025), ("DEX-02", "DEX", "Chatbot Scaling", 2021, 2025), ("DEX-03", "DEX", "Farmer Promoter Network", 2020, 2023),
                ("DEX-04", "DEX", "845 Helpline Uptake", 2022, 2025), ("CSC-01", "CSC", "Stumping & GAP Adoption", 2020, 2025), ("CSC-02", "CSC", "Shade Tree Integration", 2021, 2025),
                ("CSC-03", "CSC", "Fertilizer Optimization", 2020, 2024), ("CSC-04", "CSC", "Farmer Business Models", 2023, 2025), ("LVC-01", "LVC", "Decent Employment Tracer", 2020, 2025),
                ("LVC-02", "LVC", "Green Jobs Pipeline", 2021, 2024), ("LVC-03", "LVC", "Income Diversification", 2022, 2025), ("LVC-04", "LVC", "Youth Agripreneurs", 2021, 2025),
                ("LVC-05", "LVC", "Post-Harvest Services", 2024, 2025), ("RES-01", "RES", "Refugee Settlement Restoration", 2020, 2025), ("RES-02", "RES", "Carbon Sink Agroforestry", 2022, 2025),
                ("RES-03", "RES", "Degraded Land Recovery", 2021, 2025), ("RES-04", "RES", "Household Energy Transition", 2023, 2025)]
    sql.append("INSERT INTO org.project (project_id, program_id, name, start_year, end_year) VALUES " +
               ",".join(f"('{p}','{g}','{n}',{a},{b})" for p, g, n, a, b in projects) + " ON CONFLICT DO NOTHING;")
    sql.append("TRUNCATE org.staff_alias, pub.author_match, pub.review_queue, pub.answer_key, org.staff_assignment;")
    sql.append("DELETE FROM org.staff;")
    sql.append("\\copy org.staff (staff_id, surname, given_names, sex, is_irs, station, employed_from, employed_to, orcid, researcher_id, emails) FROM 'data/staff.csv' CSV HEADER NULL ''")
    sql.append("\\copy org.staff_assignment (staff_id, program_id, project_id, from_date, to_date, fte) FROM 'data/staff_assignment.csv' CSV HEADER NULL ''")
    sql.append("TRUNCATE pub.journal_metric;")
    sql.append("\\copy pub.journal_metric (issn, jcr_year, journal, jif, quartile, category) FROM 'data/journal_metric.csv' CSV HEADER")
    sql.append("\\copy pub.answer_key (wos_uid, seq, staff_id, defect) FROM 'data/answer_key.csv' CSV HEADER NULL ''")
    sql.append("-- records, as pub_sync.py would upsert them from the API")
    rows = [f"  ('{r['UID']}', $j${json.dumps(r, separators=(',', ':'))}$j$::jsonb)" for r in records]
    sql.append("INSERT INTO pub.record (wos_uid, data) VALUES\n" + ",\n".join(rows) + "\nON CONFLICT (wos_uid) DO UPDATE SET data = EXCLUDED.data, fetched_at = now();")
    sql.append("""-- targets so the dashboard shows status for KPI 1-3
INSERT INTO org.kpi_target (kpi_id, level, entity_id, year, target) VALUES
  ('KPI 1', 'institution', '*',   2025,  70),   -- actual 75  -> on_track
  ('KPI 1', 'program',     'DEX', 2025,  30),   -- actual 26  -> at_risk
  ('KPI 1', 'program',     'RES', 2025,  40),   -- actual 27  -> off_track
  ('KPI 2', 'institution', '*',   2025, 4.8),   -- actual 5.0 -> on_track
  ('KPI 3', 'institution', '*',   2025,   8),   -- actual 6   -> off_track (75 %)
  ('KPI 3', 'program',     'CSC', 2025,   1)    -- actual 1   -> on_track
ON CONFLICT (kpi_id, level, entity_id, year) DO UPDATE SET target = EXCLUDED.target;""")
    open(os.path.join(OUT, "load_synthetic.sql"), "w").write("\n".join(sql) + "\n")
    with open(os.path.join(OUT, "lost_papers.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["year", "staff_id", "note"])
        for y, a in lost:
            w.writerow([y, a, "only IITA author lost the affiliation; paper is not in the corpus"])
    c = Counter(dfc for _, _, _, dfc in key)
    print(f"{len(records)} records, {len(key)} IITA-affiliated author positions, {len(lost)} lost papers")
    print("defects:", dict(c))
    print("papers per year:", dict(Counter(r['static_data']['summary']['pub_info']['pubyear'] for r in records)))


if __name__ == "__main__":
    main()
