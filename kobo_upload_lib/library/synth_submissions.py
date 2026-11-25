#!/usr/bin/env python3
"""Fill the projects created by deploy_projects.py with synthetic submissions.

For testing the warehouse pipeline and dashboards only. Every value is made
up: names, phone numbers, register IDs and GPS points are random and belong to
no real person. The generator reads each form's XLSForm (examples/*.xlsx), so
it follows the form's own logic:

  - relevance: questions whose `relevant` is false are left empty, including
    whole groups and repeats (consent declined, farmer vs promoter routing ...)
  - constraints: numbers stay inside the constraint ranges, select_multiple
    honours count-selected(), regex-checked phone numbers match
  - choice_filter: cascading lists (province -> district -> sector, the UG
    sub-items per element) only offer the filtered choices
  - calculations and repeat_count, including position(..) inside repeats

Each synthetic respondent has a latent "engagement" level that pushes yes/no
answers and rating scales the same way, so the answers correlate the way real
survey data does, rather than being independent noise.

Submissions go to the OpenRosa endpoint (KC_URL/submission), exactly as Enketo
or KoboCollect would send them. Kobo refuses submissions from superusers, so
they are sent as a separate regular account that has the "Add submissions"
permission on the projects (KOBO_SUBMIT_TOKEN). Using a dedicated account,
e.g. synth_collector, also marks every synthetic record: its _submitted_by is
that account, so the records are easy to filter out or delete.

Configuration (environment):
  KOBO_URL    KPI base URL, default https://kf.kobotoolbox.org
  KC_URL      OpenRosa base URL, default KOBO_URL with kf. -> kc.
  KOBO_TOKEN  API token of the project owner (finds the projects, --clear)
  KOBO_SUBMIT_TOKEN  API token of the account that submits (not a superuser)

Usage (from the library/ folder):
  python3 synth_submissions.py --first 5            30-100 submissions to each of the first 5 projects
  python3 synth_submissions.py AC EF1 --count 50    exactly 50 each to these projects
  python3 synth_submissions.py --first 5 --clear    delete each project's existing submissions first
  python3 synth_submissions.py --first 5 --dry-run  write the XML to ./synth_out/ instead of submitting
  python3 synth_submissions.py --first 5 --year 2024 --append
                                                    add a 2024 round: interviews dated in 2024
  options: --seed N (default 2026), --min N --max N (default 30, 100), --year YYYY (default: interviews
           in the last two weeks)

Each submission records its interview time in the form's start, end and today
metadata, which the warehouse uses to date it (KoboToolbox's own
_submission_time is the upload time and cannot be backdated). --year spreads
the interviews over that year, up to today, so several rounds give the
dashboard a trend to show. Use a different --seed for each round, or the
rounds repeat the same answers.

Respondents come from a fixed pool per project (PANEL people), the same in
every round: a respondent keeps their sex, name and register ID
(rsp_program_id), so the same people turn up again in later rounds, as in a
real panel, and the warehouse can deduplicate them.

A project that already has submissions is skipped unless --clear or --append.
"""
import datetime
import math
import os
import random
import re
import sys
import uuid
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import openpyxl
import requests

from deploy_projects import EXAMPLES, KOBO_TOKEN, KOBO_URL, PROJECTS, existing_projects

KOBO_SUBMIT_TOKEN = os.environ.get("KOBO_SUBMIT_TOKEN")
KC_URL = os.environ.get("KC_URL", KOBO_URL.replace("//kf.", "//kc.")).rstrip("/")
PANEL = 150  # people per project; each submission interviews one of them

# ---------------------------------------------------------------- form model

def load_form(path):
    """Return (tree, choices, label of each choice list). The tree is a list of
    nodes; groups and repeats carry their children in node['children']."""
    wb = openpyxl.load_workbook(path, read_only=True)
    rows = list(wb["survey"].iter_rows(values_only=True))
    hdr = [str(h) for h in rows[0]]
    root, stack = [], []
    for r in rows[1:]:
        d = {k: v for k, v in zip(hdr, r) if v not in (None, "")}
        t = str(d.get("type", "")).strip()
        if not t:
            continue
        if t in ("end_group", "end_repeat", "end group", "end repeat"):
            stack.pop()
            continue
        parts = t.split()
        node = {"type": parts[0], "list": parts[1] if len(parts) > 1 else None,
                "name": d["name"], "row": d}
        (stack[-1]["children"] if stack else root).append(node)
        if parts[0] in ("begin_group", "begin_repeat"):
            node["children"] = []
            stack.append(node)
    crows = list(wb["choices"].iter_rows(values_only=True))
    chdr = [str(h) for h in crows[0]]
    choices = {}
    for r in crows[1:]:
        d = {k: v for k, v in zip(chdr, r) if v not in (None, "")}
        if d.get("list_name"):
            d["name"] = str(d["name"])
            choices.setdefault(d["list_name"], []).append(d)
    return root, choices


def fetch_xform(session, uid=None, base=None):
    """Root tag attributes and the __version__ value of the deployed form `uid` (or the only form listed), read from
    the OpenRosa form list at `base` (default KC_URL). Returns (version, __version__ calculation)."""
    return _xform(session, uid, base or KC_URL)[1:3]


def collector_xform(collector_url):
    """The one form behind a data collector's own address (https://kc.../collector/<token>, the KoboCollect server URL
    of a person's data-collector link): no account needed, the token in the address is the credential.
    Returns (asset uid, version, __version__ calculation, formhub uuid): on this route Kobo has no username to find the
    form with, so a submission must carry the form's own uuid (<formhub><uuid>) or it is refused with "Username or ID
    required"."""
    import requests
    return _xform(requests.Session(), None, collector_url.rstrip("/"))


def _xform(session, uid, base):
    xml_headers = {"X-OpenRosa-Version": "1.0", "Accept": "text/xml, application/xml, */*"}   # override a JSON-only session
    forms = session.get(f"{base}/formList", headers=xml_headers, timeout=60)
    if forms.status_code in (401, 403):
        raise SystemExit(f"{base}/formList refused the request (HTTP {forms.status_code}): is the address right and not revoked?")
    forms.raise_for_status()
    ns = {"x": "http://openrosa.org/xforms/xformsList"}
    listed = ET.fromstring(forms.content).findall("x:xform", ns)
    if uid is None:
        if len(listed) != 1:
            raise SystemExit(f"{base}/formList lists {len(listed)} forms; expected exactly one (a data collector reaches one form)")
        uid = listed[0].findtext("x:formID", namespaces=ns)
    for f in listed:
        if f.findtext("x:formID", namespaces=ns) == uid:
            xml = session.get(f.findtext("x:downloadUrl", namespaces=ns), headers=xml_headers, timeout=60).text
            break
    else:
        raise SystemExit(f"{uid} is not in {base}/formList (is it deployed?)")
    root = re.search(rf'<{uid} id="{uid}" version="([^"]*)"', xml)
    ver = re.search(r'nodeset="/[^/]+/__version__"[^>]*calculate="\'([^\']*)\'"', xml)
    # Kobo stores the form's uuid as a calculation (<bind nodeset="/uid/formhub/uuid" calculate="'abc...'"/>), and older
    # forms have it as text in the instance: accept both
    fh = (re.search(r'nodeset="/[^/"]+/formhub/uuid"[^>]*calculate="\'([^\']+)\'"', xml)
          or re.search(r"<formhub>\s*<uuid>\s*([^<\s]+)\s*</uuid>\s*</formhub>", xml))
    return uid, root.group(1), ver.group(1) if ver else None, fh.group(1) if fh else None


# ---------------------------------------------------------------- expressions

def to_python(expr):
    """Translate the XPath subset used in these forms to a Python expression."""
    e = re.sub(r"jr:choice-name\(([^,]+),\s*'[^']*'\)", r"\1", expr)  # a choice's label: the code will do
    e = e.replace("count-selected(", "count_selected(").replace("selected-at(", "selected_at(").replace("position(..)", "POS")
    e = re.sub(r"\$\{(\w+)\}", r"V('\1')", e)
    e = re.sub(r"\bdiv\b", "/", re.sub(r"\bmod\b", "%", e))  # XPath arithmetic operators
    e = re.sub(r"(?<![\w'.])\.(?![\w.])", "DOT", e)
    e = re.sub(r"(?<![!<>=])=(?!=)", "==", e)
    e = re.sub(r"\bnot\(", "not_(", e)
    e = re.sub(r"\bif\(", "if_(", e)
    e = re.sub(r"\bregex\(([^,]+),\s*'", r"regex(\1, r'", e)  # the pattern is a regex, not an escaped string
    return e


class Ctx:
    """Values of one submission; scopes are the repeat instances being filled."""

    def __init__(self):
        self.scopes = [{}]
        self.pos = 0

    def get(self, name):
        for s in reversed(self.scopes):
            if name in s:
                return s[name]
        return ""

    def set(self, name, value):
        self.scopes[-1][name] = value

    def eval(self, expr, dot=None):
        env = {
            "V": self.get, "DOT": dot, "POS": self.pos,
            "selected": lambda v, c: c in str(v).split(),
            "count_selected": lambda v: len(str(v).split()),
            "selected_at": lambda v, i: (str(v).split() + [""] * (int(i) + 1))[int(i)],
            "int": int,
            "count": lambda v: int(v or 0),  # count(${repeat}): the instances filled, recorded under the repeat's name
            "not_": lambda x: not x,
            "if_": lambda c, a, b: a if c else b,
            "coalesce": lambda a, b: a if a not in ("", None) else b,
            "regex": lambda v, p: re.search(p, str(v)) is not None,
        }
        try:
            return eval(to_python(expr), {"__builtins__": {}}, env)
        except TypeError:  # comparing an empty value with a number: XPath gives false
            return False


# ---------------------------------------------------------------- value pools

FIRST = {
    "RWA": {"female": ["Claudine", "Josiane", "Immaculée", "Vestine", "Marie Claire", "Esperance", "Jeanne",
                       "Alphonsine", "Speciose", "Clementine", "Donatille", "Chantal", "Odette", "Agnès", "Solange"],
            "male": ["Jean Bosco", "Emmanuel", "Théogène", "Innocent", "Jean Pierre", "Faustin", "Célestin",
                     "Fidèle", "Vincent", "Anastase", "Eric", "Olivier", "Damascène", "Alexis", "Joseph"]},
    "UGA": {"female": ["Grace", "Sarah", "Harriet", "Annet", "Florence", "Joyce", "Prossy", "Esther", "Ruth",
                       "Agnes", "Juliet", "Christine"],
            "male": ["Moses", "Robert", "Godfrey", "Patrick", "Ivan", "Samuel", "Denis", "Ronald", "Joseph",
                     "Emmanuel", "Isaac", "Henry"]},
}
LAST = {
    "RWA": ["Uwimana", "Mukamana", "Niyonzima", "Habimana", "Nsengiyumva", "Uwase", "Mukeshimana", "Hakizimana",
            "Ndayisaba", "Nyirahabimana", "Bizimana", "Mugisha", "Iradukunda", "Twagirayezu", "Uwamahoro",
            "Munyaneza", "Ntawukuriryayo", "Kayitesi", "Nkurunziza", "Uwera"],
    "UGA": ["Ssemakula", "Nakato", "Mugisha", "Tumusiime", "Kato", "Nalwanga", "Byaruhanga", "Akello",
            "Ssali", "Namubiru", "Kyomuhendo", "Okello", "Atuhaire", "Lubega", "Nansubuga", "Kiggundu"],
}
RW_DISTRICTS = {"north": ["Burera", "Gakenke", "Gicumbi", "Musanze", "Rulindo"],
                "south": ["Gisagara", "Huye", "Kamonyi", "Muhanga", "Nyamagabe", "Nyanza", "Nyaruguru", "Ruhango"],
                "east": ["Bugesera", "Gatsibo", "Kayonza", "Kirehe", "Ngoma", "Nyagatare", "Rwamagana"],
                "west": ["Karongi", "Ngororero", "Nyabihu", "Nyamasheke", "Rubavu", "Rusizi", "Rutsiro"],
                "kigali": ["Gasabo", "Kicukiro", "Nyarugenge"]}
RW_PLACES = ["Gisenyi", "Rugarama", "Kabuga", "Nyamata", "Gahanga", "Rukoma", "Kinyinya", "Rusasa", "Gatare",
             "Mubuga", "Kibirizi", "Rwimbogo", "Nyagisozi", "Bushoki", "Murambi", "Kigarama", "Rubona",
             "Gitarama", "Rwesero", "Nyabitare", "Kamatana", "Ruhanga", "Mataba", "Busasamana", "Kanombe"]
# rough centre of each Rwandan province, for GPS points
RW_CENTRE = {"north": (-1.62, 29.92), "south": (-2.45, 29.65), "east": (-1.95, 30.45),
             "west": (-2.15, 29.35), "kigali": (-1.95, 30.06)}
COUNTRY_CENTRE = {"RWA": (-1.95, 29.9), "UGA": (0.35, 32.0)}

UG_ORGS = ["Uganda Coffee Development Authority", "NUCAFE", "Hanns R. Neumann Stiftung", "Kyagalanyi Coffee Ltd",
           "Ankole Coffee Producers Cooperative", "Bukonzo Joint Cooperative", "NARO - NaCORI", "IITA Uganda",
           "Mbale District Local Government", "Masaka District Local Government", "Ibero Uganda",
           "Olam Uganda", "Kibinge Coffee Farmers Cooperative", "Makerere University", "Solidaridad East Africa"]
UG_ORG_FOCUS = ["Coffee extension and farmer training", "Coffee buying and export", "Farmer cooperative marketing",
                "Agricultural research", "Agribusiness development", "Climate-smart agriculture promotion",
                "Value-chain finance", "Local government agricultural services"]
UG_ORG_MODEL = ["Cooperative model with bulk marketing", "Out-grower scheme with certified buyers",
                "Social enterprise with fee-for-service extension", "Lead-farmer model",
                "Public extension with private partners", "Contract farming"]
UG_MODEL_TEXT = {
    "customers": ["Cooperatives and certified exporters", "Local middlemen for cherry, cooperatives for FAQ",
                  "Washing stations and roasters"],
    "value_prop": ["Consistent quality FAQ from climate-smart plots", "Certified sustainable coffee",
                   "Higher-grade dried cherry with traceability"],
    "channels": ["Sell through the cooperative store", "Direct to exporters via group marketing",
                 "Mix of direct and phone-based buyer contacts"],
    "relationships": ["Long-term contracts with the cooperative", "Repeat buyers built on trust",
                      "Membership in a farmer group"],
    "revenue": ["Coffee sales plus intercrop banana and beans", "Premiums from certification",
                "Sale of seedlings and value-added coffee"],
    "key_activities": ["Mulching, shade trees and pruning", "Post-harvest handling and drying",
                       "Record keeping and group marketing"],
    "partnerships": ["Cooperative, UCDA extension and input dealers", "Exporters and microfinance",
                     "Research and NGOs for training"],
    "cost_structure": ["Labour, inputs and seedlings", "Transport and processing", "Hired labour at harvest"],
    "key_resources": ["Land, clean seedlings and family labour", "Drying tarpaulins and storage",
                      "Access to credit and knowledge"],
}
UG_SWOT = {
    "s": ["Long farming experience", "Family labour available", "Membership in cooperatives",
          "Willingness to adopt new practices", "Own land for coffee"],
    "w": ["Small and fragmented plots", "Limited access to credit", "Low record keeping",
          "Poor post-harvest handling", "Ageing farmers"],
    "o": ["Rising demand for sustainable coffee", "Government coffee roadmap", "Mobile money and digital extension",
          "Certification premiums", "Donor-funded CSA programmes"],
    "t": ["Erratic rainfall and drought", "Price volatility", "Pests such as the coffee wilt and twig borer",
          "Middlemen buying at low prices", "Land fragmentation"],
}
OTHER_TEXT = ["Neighbour told me", "Church group", "Village leader", "Cooperative meeting", "Local radio programme",
              "Relative", "Market day", "Farmer field school"]
OTHER_ANSWER = ["Answer not on the list", "Respondent described another reason", "Mixed reasons",
                "Depends on the season"]
DECLINE = ["No time today", "Not interested", "Busy with harvest", "Wants to consult spouse first"]
ENUM_COMMENT = ["Interview went well", "Respondent was busy, interview was short", "Network was poor during the call",
                "Respondent asked for more training", "Some questions needed explaining twice"]
RESP_COMMENT = ["Thank you for the training", "We need more visits from the promoter",
                "Please bring more booklets", "The app should work offline", "More training on the chatbot",
                "Good exercise, the elements were clear"]
NEEDS = ["Clean planting material", "More training for farmers", "Tools for de-budding", "Disinfectant (JIK)",
         "Market access for banana", "Radio programmes on BXW"]
# Uganda: subcounties of the SNS, Tracer and GSTIC districts, parishes/villages, and the district centres for GPS
UG_SUBCOUNTY = {"sironko": ["Buyobo", "Busulani", "Butandiga", "Bukhulo", "Masaba", "Bumasifwa", "Zesui"],
                "bulambuli": ["Buginyanya", "Muyembe", "Bunambutye", "Bulegeni", "Simu", "Bukhalu", "Lusha"],
                "kabarole": ["Hakibaale", "Kicwamba", "Busoro", "Ruteete", "Karambi", "Mugusu"],
                "kasese": ["Maliba", "Bugoye", "Kyabarungira", "Kisinga", "Kitholhu", "Mahango"],
                "kamwenge": ["Kahunge", "Nkoma", "Bigodi", "Mahyoro", "Ntara", "Kamwenge Town Council"],
                "kikuube": ["Kyangwali", "Kabwoya", "Buhimba", "Bugambe", "Kiziranfumbi"],
                "adjumani": ["Dzaipi", "Pakelle", "Ofua", "Ciforo", "Itirikwa", "Ukusijoni"],
                "yumbe": ["Kululu", "Romogi", "Odravu", "Kuru", "Ariwa", "Drajini"],
                "luweero": ["Zirobwe", "Kikyusa", "Butuntumula", "Kamira", "Katikamu", "Makulubita", "Bamunanika",
                            "Kalagala", "Nyimbwa"],
                "manafwa": ["Bugobero", "Butta", "Bukhofu", "Bukusu", "Butiru", "Sibanga", "Nalondo", "Namabya",
                            "Bupoto", "Khabutoola"]}
UG_PLACES = ["Kikoma", "Kyalugondo", "Musale", "Kasana", "Bukalabi", "Namakofu", "Bulindi", "Kiwanguzi", "Nakaseeta",
             "Bunaseke", "Bumwangu", "Bukhaweka", "Bumasikye", "Namunyu", "Bunabuso", "Bumbo", "Khatsonga",
             "Bunamboko", "Mabanga", "Bubutu"]
UG_CENTRE = {"luweero": (0.84, 32.47), "manafwa": (0.91, 34.30), "sironko": (1.23, 34.25), "bulambuli": (1.33, 34.38),
             "kabarole": (0.65, 30.27), "kasese": (0.18, 30.08), "kamwenge": (0.19, 30.45),
             "kikuube": (1.25, 31.0), "adjumani": (3.38, 31.79), "yumbe": (3.47, 31.25), "masaka": (-0.33, 31.73),
             "mukono": (0.35, 32.75), "mubende": (0.56, 31.39), "ibanda": (-0.13, 30.5), "mbale": (1.08, 34.17),
             "gulu": (2.78, 32.3), "lira": (2.25, 32.9), "zombo": (2.51, 30.91), "nebbi": (2.48, 31.09),
             # the REDAA settlements
             "rwamwanja": (-0.13, 30.62), "kyangwali": (1.2, 30.75), "pagirinya": (3.44, 31.87), "bidibidi": (3.5, 31.38)}
WEST_COOPS = ["Bukonzo Joint Cooperative Union", "Kabarole Coffee Farmers Association", "Kamwenge Robusta Growers",
              "Rwenzori Farmers Cooperative", "Kicwamba Coffee Group"]
PLOT_NOTES = ["Well pruned, vigorous bushes", "Old bushes, needs stumping", "Some coffee wilt seen near the road",
              "Good shade from banana and Albizia", "Steep slope, signs of erosion", "Weedy, needs mulching"]
CROPS_AFTER = ["Beans", "Cassava", "Sweet potatoes", "Maize", "Vegetables", "Coffee"]
RETREAT_TOPICS = ["Team building across units", "Work-life balance", "Communication between programmes and support services",
                  "Career growth and training opportunities", "Staff welfare and health", "Planning for the next year",
                  "Recognising achievements", "Resource mobilisation", "Safety and security at work", "Digital tools for our work"]
RETREAT_COMMENTS = ["Looking forward to it", "Please choose a venue outside Kigali", "More outdoor activities",
                    "Keep the sessions short and interactive", "Invite colleagues from the field stations"]
BANANA_CULTIVARS = ["Barabeshya", "Inzirabahima", "Igisahira", "Nyiramabuye", "Kotsi", "Yangambi"]
# Uganda: districts by region (typed district names), the REDAA settlements and their zones
UG_DISTRICTS = {"central": ["Luweero", "Masaka", "Mukono", "Mubende"], "western": ["Kabarole", "Kasese", "Kamwenge", "Ibanda"],
                "eastern": ["Manafwa", "Sironko", "Bulambuli", "Mbale"], "northern": ["Gulu", "Lira", "Zombo", "Nebbi"]}
SETTLEMENT_ZONES = {"rwamwanja": ["Base Camp", "Kaihora", "Nkoma", "Mahani", "Bwiriza"],
                    "kyangwali": ["Kasonga", "Maratatu", "Kagoma", "Kirokole", "Mombasa"],
                    "pagirinya": ["Block A", "Block B", "Block C", "Block D"],
                    "bidibidi": ["Zone 1", "Zone 2", "Zone 3", "Zone 4", "Zone 5"]}
RED_TEXT = {
    "frm_veg_types": ["Cabbage, tomatoes and onions", "Sukuma wiki and amaranthus", "Eggplant and okra", "Tomatoes and green pepper",
                      "Pumpkin leaves and cowpea leaves"],
    "frm_seed_business": ["Agro-vet shop at the trading centre", "None in the community", "A group multiplying bean seed",
                          "Vine multipliers for sweet potatoes", "Seed traders on market day"],
    "eco_nonfarm_activities": ["Brick making, boda boda", "Petty trade in the settlement market", "Casual labour on host farms",
                               "Tailoring", "Selling charcoal and firewood", "None"],
    "env_trees_afforest_species": ["Eucalyptus and pine", "Grevillea and Markhamia", "Mango and jackfruit", "Neem and Cassia",
                                   "Musizi and Albizia"],
    "env_trees_woodlot_species": ["Eucalyptus", "Pine and eucalyptus", "Cassia siamea and Grevillea", "Teak"],
    "env_trees_garden_species": ["Mango, avocado and jackfruit", "Grevillea, Markhamia and Albizia", "Ficus, Cordia and mango",
                                 "Neem, orange and pawpaw"],
    "env_trees_bee_species": ["African honey bee", "Local bees", "Stingless bees"],
    "frm_varieties_coffee": ["KR lines (clonal Robusta)", "Robusta seedlings from UCDA", "SL14 and SL28"],
    "frm_varieties_beans": ["NAROBEAN 6 (red)", "NABE 15", "NAROBEAN 3", "Red iron-rich beans from the project"],
    "frm_varieties_ofsp": ["NASPOT 8", "Kabode", "Vita", "NASPOT 13"],
    "env_soil_none_why": ["Cannot afford fertilizer", "The soil is still fertile", "No animals for manure", "Did not know about it"],
    "org_mechanism": ["Wheelbarrow", "Heap", "Sacks", "Basins"], "org_unit": ["Bags", "Basins", "Headloads", "Wheelbarrows"],
    "env_soil_residues": ["Maize stover", "Bean husks", "Banana leaves and stems", "Sorghum stalks"],
    "env_soil_org_chall": ["Labour to carry the manure", "Not enough animals", "Termites eat the mulch", "Takes long to decompose"],
    "env_soil_inorg_txt": ["NPK, 1 bag of 50 kg, 150,000 UGX", "DAP, 25 kg, 90,000 UGX", "Urea, 10 kg, 35,000 UGX"],
    "env_soil_inorg_chall": ["Too expensive", "Not available nearby", "Fake products", "Burns the crops when rain is little"],
    "env_drivers_human": ["Charcoal burning and tree cutting", "Bush burning", "Overgrazing", "Cutting trees for firewood and building",
                          "Over-cultivation of small plots"],
    "env_drivers_natural_txt": ["Prolonged drought", "Floods in the rainy season", "Strong winds", "Erratic rainfall"],
    "env_livelihood_new": ["Petty trade", "Casual labour", "Charcoal selling", "Brick making", "Tailoring"],
    "exp_training_content": ["Planting iron-rich beans", "Growing orange-fleshed sweet potatoes", "Soil and water conservation",
                             "Kitchen gardens", "Post-harvest handling"],
    "exp_training_provider": ["IITA", "NARO", "Self Help Africa", "Lutheran World Federation", "District agricultural officer",
                              "World Vision", "Danish Refugee Council"],
    "out_csa_reverse_txt": ["Agroforestry and woodlots", "Soil conservation and mulching", "Water harvesting", "Tree planting"],
    "nds_improve_open": ["More demonstrations in the zones", "Provide seedlings and vines on time", "Follow-up visits by extension staff",
                         "Train women and youth groups"],
    "mdd_items_m": ["Posho and beans", "Tea with sugar", "Cassava and greens", "Sweet potatoes and tea", "Rice and beans", "Porridge"],
    "mdd_items_c": ["Breast milk", "Porridge", "Mashed sweet potato", "Breast milk and porridge", "Beans soup with posho"],
}
# AOS / ICT practice details (prc_detail): by practice code, then by crop where it matters
PRC_DETAIL = {
    "improved_variety": {"coffee": ["KR lines (clonal Robusta)", "Robusta cuttings from the UCDA nursery", "KR 6 and KR 7"],
                         "beans": ["NABE 15", "NABE 17", "Masavu", "Kanyebwa", "Nambale omumpi"],
                         "maize": ["Longe 5", "Longe 10H", "Bazooka hybrid", "DK 777"]},
    "pesticide": ["Dudu Cyper", "Rocket", "Ridomil", "Mancozeb", "Imidacloprid"],
    "other_pdm": ["Picking infested berries", "Ant baits", "Field sanitation"],
    "other_fertility": ["Compost", "Coffee husks", "Green manure"],
    "other_cultural": ["Ridging", "Crop rotation", "Earthing up"],
    "ph_sorting": ["Tarpaulin and hands", "Sorting table"], "ph_grading": ["Sieves", "Grading by hand"],
    "ph_storage": ["PICS bags", "Raised granary", "Store room in the house", "Hermetic silo"],
    "ph_drying": ["Tarpaulin", "Raised drying rack", "Cemented floor"],
    "other": ["Mulching with banana leaves", "Sun drying on mats", "Trench cleaning"]}
ICEBREAKERS = ["Two truths and a lie", "Human bingo", "Desert island", "Speed networking"]
UG_COOPS = ["Zirobwe Coffee Farmers Cooperative", "Kikyusa Farmers Group", "Bugobero Arabica Growers", "Manafwa Coffee Union",
            "Bamunanika Women in Coffee", "Butta Coffee Farmers Association", "Nalondo Youth Coffee Group"]
UG_RADIO = ["CBS FM", "Radio Simba", "Radio Elgon", "Open Gate FM", "Signal FM", "Radio Uganda"]
SHADE_TREES = ["Albizia (Mugavu)", "Ficus natalensis (Mutuba)", "Grevillea", "Cordia africana (Mukebu)", "Jackfruit (Ffene)",
               "Markhamia (Musambya)", "Maesopsis (Musizi)", "Avocado", "Banana", "Mango"]
TRAINERS = ["UCDA extension officer", "NUCAFE", "IITA Stepwise team", "Hanns R. Neumann Stiftung",
            "District agricultural officer", "Kyagalanyi Coffee", "Cooperative extension worker"]
INFO_SOURCES = ["Radio programme", "Coffee buyer", "Input dealer", "Church announcement", "SMS from UCDA",
                "Farmer field day", "Neighbouring district relative"]
DECISION_WHY = {"yes": ["Yields went up after a few seasons", "Trees became healthier and more productive",
                        "Advised by the extension officer and it worked", "Coffee now withstands the dry season better",
                        "Neighbours who did it earn more"],
                "no": ["Could not afford the inputs", "Fear of losing harvest during the recovery period",
                       "Garden is still young", "Did not get enough information", "Land is too small"]}
ENCOURAGE = ["Subsidised fertilizer", "Demonstration plots nearby", "Training by extension officers",
             "Seeing results on a neighbour's farm", "Credit for inputs", "Free shade-tree seedlings",
             "Better coffee prices"]
DISCOURAGE = ["High cost of fertilizer", "Loss of income while stumped trees recover", "Lack of labour",
              "Fake inputs on the market", "Shade trees competing with coffee", "Small land holdings",
              "Low coffee prices"]
YIELD_DOWN = ["Drought in the last season", "Trees still recovering from stumping", "Pest attack (twig borer)",
              "Theft of coffee", "Could not afford fertilizer this year"]
APP_STATUS = ["App asks for an update that fails", "Cannot log in", "App closes when opening the diagnosis screen",
              "Pictures and videos not downloaded", "Phone storage full, app does not open"]


# ---------------------------------------------------------------- generator

class Respondent:
    """One synthetic respondent: generates and records the answers of a submission."""

    def __init__(self, rng, country, form_code, team, person=0):
        self.rng, self.country, self.code, self.team = rng, country, form_code, team
        who = random.Random(f"{form_code}-person-{person}")  # who they are: the same in every round
        self.sex = who.choice(["female", "male"])
        self.first = who.choice(FIRST[country][self.sex])
        self.last = who.choice(LAST[country])
        if form_code == "ICT":  # PO member number
            self.program_id = f"PO-{who.randint(1000, 9999)}"
        else:  # the project register's ID: Olam farmer IDs in Uganda, ICT4BXW in Rwanda
            self.program_id = f"OLM-{who.randint(100000, 999999)}" if country == "UGA" else f"BXW-{who.randint(10000, 99999)}"
        self.engage = rng.betavariate(3, 2)  # 0 = disengaged, 1 = very engaged
        self.ctx = Ctx()
        self.asked = set()  # repeat keys already answered: a practice per crop and season, a tree species
        self.when = None    # the interview start, set by interview()

    # ---- helpers
    def interview(self, year=None):
        """Pick the interview start: a working-hours time in `year` (not after
        today), or in the last two weeks. The country's UTC offset is kept."""
        r, now = self.rng, datetime.datetime.now()
        if year:
            first = datetime.date(year, 1, 1)
            last = min(datetime.date(year, 12, 31), now.date())
            day = first + datetime.timedelta(days=r.randint(0, (last - first).days))
        else:
            day = now.date() - datetime.timedelta(days=r.randint(0, 14))
        tz = datetime.timezone(datetime.timedelta(hours=2 if self.country == "RWA" else 3))
        self.when = datetime.datetime.combine(day, datetime.time(r.randint(8, 16), r.randint(0, 59), r.randint(0, 59)),
                                              tz)
        return self

    def phone(self):
        r = self.rng
        pre = r.choice(["78", "79", "72", "73"]) if self.country == "RWA" else r.choice(["77", "78", "70", "75"])
        return "0" + pre + "".join(str(r.randint(0, 9)) for _ in range(7))

    def person(self):
        return f"{self.rng.choice(FIRST[self.country][self.rng.choice(['female', 'male'])])} {self.rng.choice(LAST[self.country])}"

    def yes_p(self, name):
        fixed = {"adm_consent": .94, "adm_consent_undstd": .96, "adm_eligible": .95, "adm_cati_time_ok": .9,
                 "adm_cati_battery_ok": .93, "exp_receiver_present": .85, "cls_incentive_confirm": .97,
                 "rsp_recontact": .9, "nds_more": .9, "nds_useful": .9, "tec_phone_own": .8,
                 "tec_phone_access": .6, "rsp_prior_contact": .3, "eco_income_nonfarm": .45,
                 "eli_item_add_any": .4, "pro_org_model": .6, "tec_app_functional": .78, "mon_issue_resolved": .7,
                 "exp_demo": .35, "exp_demo_other": .15, "exp_training": .45, "tree_prune": .7,
                 "ef0_registered_farmers": .85, "fsn_mdd_mother": .35, "mdd_ate": .85, "frm_livestock_any": .6,
                 "env_drivers_natural": .5, "env_livelihood_changed": .3, "use_csa_current": .55, "exp_csa_support": .35,
                 "mon_cascade": .75, "mon_engage_2w": .7, "mon_cascade_confirm": .55, "exp_demo_hosted": .2}
        if name == "sns_shade_has":  # matches the practice list asked just before
            return .97 if "shade" in str(self.ctx.get("sns_gaps_applied")).split() else .25
        if name == "mon_issue_open":  # a technician sees a challenge when the app or phone has problems
            bad = self.ctx.get("tec_app_functional") == "no" or any(
                v and v != "none" for v in (self.ctx.get("mon_device_audit"), self.ctx.get("mon_app_audit")))
            return .9 if bad else .25
        return fixed.get(name, .25 + .6 * self.engage)

    def pick_one(self, node, opts):
        r, name = self.rng, node["name"]
        names = [o["name"] for o in opts]
        if names == ["yes", "no"] or set(names) == {"yes", "no"}:
            return "yes" if r.random() < self.yes_p(name) else "no"
        if name in ("prc_code", "tree_species"):  # not twice in one record (the "other" codes may repeat)
            key = (name, self.ctx.get("prc_crop"), self.ctx.get("prc_season")) if name == "prc_code" else (name,)
            fresh = [o for o in opts if o["name"].startswith("other") or key + (o["name"],) not in self.asked]
            pick = r.choices([o["name"] for o in fresh], [.05 if o["name"] == "other" else 1 for o in fresh])[0]
            self.asked.add(key + (pick,))
            return pick
        if name == "rsp_sex":
            return self.sex
        if name == "adm_enum_id":
            return r.choice(self.team) if r.random() > .02 or "other" not in names else "other"
        if name == "rsp_role" and self.code in ("EF1", "EF0"):
            return "farmer" if r.random() < .7 else "promoter"
        if name in ("alter_adopt_stump", "alter_adopt_fert", "alter_adopt_shade"):
            # contacts tend to share the respondent's practices (homophily)
            mine = name.rsplit("_", 1)[1] in str(self.ctx.get("sns_gaps_applied")).split()
            u = r.random()
            return "dont_know" if u < .08 else "yes" if u < (.75 if mine else .35) else "no"
        if name in ("ay_crop", "prc_crop"):  # a row per crop the farmer said they grow
            grown = [n for n in str(self.ctx.get("frm_crops")).split() if n in names]
            if grown:
                return r.choice(grown)
        if name.endswith("_area_unit") and self.ctx.get("frm_land_unit") in names:  # the farm's unit
            return self.ctx.get("frm_land_unit")
        if name == "rsp_displaced":
            return "refugee" if r.random() < .55 else "host"
        if name == "rsp_displaced_origin":  # south-west settlements host Congolese, north-west South Sudanese
            west = self.ctx.get("adm_adm1") == "southwest"
            u = r.random()
            return (("cod" if u < .8 else "bdi" if u < .9 else "rwa" if u < .95 else "other") if west
                    else ("ssd" if u < .95 else "cod" if u < .98 else "other"))
        if name == "hhd_cohabit_band":  # the band of the household size just given
            n = self.ctx.get("hhd_size")
            if isinstance(n, int) and n > 0:
                return "lt3" if n < 3 else "3_5" if n <= 5 else "6_8" if n <= 8 else "gt8"
        if name.startswith("fsn_fies_"):  # FIES items get rarer with severity; refugee households worse off
            sev = ["worried", "healthy", "fewfoods", "skipped", "ateless", "ranout", "hungry", "wholeday"].index(name[9:])
            base = (.8 if self.ctx.get("rsp_displaced") == "refugee" else .55) * (1.1 - .6 * self.engage)
            u = r.random()
            return "98" if u < .03 else "99" if u < .04 else "1" if u < .04 + base * .82 ** sev else "0"
        if name == "adm_mode":  # the form's mode when it sets one (phone survey, monitoring visit ...)
            return str(node["row"].get("default") or ("in_person" if r.random() < .85 else "phone"))
        if name == "eco_share_nonag_12m" and self.ctx.get("eco_share_ag_12m") in names:
            # the two shares add up to 100%: map the farming band to its complement band
            return {"0": "5", "1": "5", "2": "4", "3": "3", "4": "2", "5": "1"}[self.ctx.get("eco_share_ag_12m")]
        default = node["row"].get("default")
        if default and str(default) in names and r.random() < .9:
            return str(default)
        numeric = [n for n in names if re.fullmatch(r"-?\d+", n)]
        weights = []
        for n in names:
            if n.startswith("-") or n in ("dont_know", "refused", "dk"):
                w = .03
            elif n == "other":
                w = .05
            elif n == "none":
                w = .08
            elif n in numeric:  # rating scale: higher codes more likely for engaged respondents
                vals = sorted(int(x) for x in numeric if not x.startswith("-"))
                lo, hi = vals[0], vals[-1]
                x = (int(n) - lo) / ((hi - lo) or 1)
                w = math.exp(-((x - (.2 + .75 * self.engage)) ** 2) / .08) + .05
            else:
                w = 1
            weights.append(w)
        return r.choices(names, weights)[0]

    def pick_many(self, node, opts):
        r, name = self.rng, node["name"]
        names = [o["name"] for o in opts]
        if name == "eli_item_validate":  # accept most of the proposed sub-items
            keep = [n for n in names if r.random() < .55 + .4 * self.engage]
            return keep or [r.choice(names)]
        if name == "out_practice_control" and self.ctx.get("out_new_learned"):
            learned = [n for n in self.ctx.get("out_new_learned").split() if n in names and n != "none"]
            if learned:
                return [n for n in learned if r.random() < .5 + .4 * self.engage] or [learned[0]]
        if name in ("frm_crops", "exp_demo_crops") and self.ctx.get("rsp_displaced") == "refugee":
            names = [n for n in names if n != "coffee"]
        p_none = (.35 if name in ("mon_device_audit", "mon_app_audit", "nsc_challenges", "exp_session_problems")
                  else .18 if name == "sns_gaps_applied" else .08 * (1.5 - self.engage))
        if "none" in names and r.random() < p_none:
            return ["none"]
        pool = [n for n in names if n not in ("none", "other") and not n.startswith("-")]
        cap = re.search(r"count-selected\(\.\) <= (\d+)", str(node["row"].get("constraint", "")))
        cap = int(cap.group(1)) if cap else 5  # "select at most N"
        k = min(len(pool), cap, max(1, round(r.triangular(1, min(5, len(pool)), 1 + 2 * self.engage))))
        out = r.sample(pool, k)
        if "other" in names and r.random() < .07 and len(out) < cap:
            out.append("other")
        return [n for n in names if n in out]  # keep list order

    def number(self, node, decimal):
        r, name = self.rng, node["name"]
        cons = node["row"].get("constraint", "")
        c = self.ctx
        if any(c.get(ref) == "" for ref in re.findall(r"\$\{(\w+)\}", cons)):
            return ""  # bounded by a question left blank: no value can pass, so leave this blank too
        # counts that must add up: ". + ${part} = ${total}" (male + female = total, age bands = household size)
        m = re.fullmatch(r"(?:\. >= 0 and )?\(?\. ((?:\+ \$\{\w+\} ?)+)\)? = \$\{(\w+)\}", cons.strip())
        if m:
            parts = re.findall(r"\$\{(\w+)\}", m.group(1))
            return int(c.get(m.group(2)) or 0) - sum(int(c.get(p) or 0) for p in parts)
        if name.startswith("hhd_age_"):  # bands before the last: share out what is left of the household
            left = int(c.get("hhd_size") or 0) - sum(int(c.get(b) or 0) for b in
                                                     ("hhd_age_u7", "hhd_age_7_14", "hhd_age_15_24", "hhd_age_25_64"))
            if name == "hhd_age_25_64":  # most of the remaining adults; the over-65s get what is left
                return max(0, left - (1 if r.random() < .3 else 0))
            return r.randint(0, max(0, min(left, 3)))
        if name == "ay_area" and c.get("ay_crop") == "coffee" and c.get("coffee_area_s1"):  # a perennial: same area
            return c.get("coffee_area_s1")
        before = c.get(name[:-6] + "_before") if name.endswith("_after") else None
        if isinstance(before, int) and before > 0:  # a yield after adopting a practice follows the yield before it
            return int(round(before * r.uniform(.75, 1.4 + .8 * self.engage), -1))
        if "-98" in cons and name not in ("hhd_size", "frm_land") and r.random() < .02:  # totals others depend on
            return -98
        ug = self.country == "UGA"
        ranges = [("leased_in", 0, 2), ("leased_out", 0, 1), ("prc_area", 0.1, 3), ("land_hired", 0, 2), ("land_cultivated", 0.3, 5), ("land_other", 0, 1.5), ("ay_area", 0.1, 2),
                  ("yield_kg", 20, 1500), ("org_kg", 20, 2000), ("org_price", 0, 60000), ("energy_cost", 2000, 40000),
                  ("inc_amount", 50000, 3000000), ("afforest_area", 0, 2), ("afforest_n", 0, 200), ("beehives", 0, 6),
                  ("woodlot_area", 0, 2), ("frm_improved_", 0, 1.5), ("challenges_months", 3, 120),
                  ("displaced_years", 1, 30), ("training_months", 1, 36), ("lvstk_n", 1, 12),
                  ("rsp_age", 28, 65) if self.code == "UG" else ("rsp_age", 18, 75),
                  ("exp_years", 1, 12) if self.code == "FPB" else ("exp_years", 2, 30), ("org_years", 1, 40), ("rank_item", 3, 9),
                  ("qty_booklet", 0, 40), ("qty_poster", 0, 15), ("est_farmers", 20, 800),
                  ("est_farms", 10, 500), ("est_area", 2, 120), ("visit_farms", 1, 4), ("visit_times", 1, 8),
                  ("supported_n", 0, 25), ("farmers_registered", 0, 60), ("selfconf", 0, 5), ("rate_", 0, 5),
                  ("rev_product_12m_beer", 0, 300000),
                  ("rev_product", 300000, 6000000) if ug else ("rev_product", 0, 800000),
                  ("expenditure", 20000, 250000) if ug else ("expenditure", 3000, 40000),
                  ("hhd_size", 2, 12), ("educ_years", 0, 16), ("mon_reg_total", 0, 40), ("mon_diag_total", 0, 30),
                  ("mon_peer_share_n", 0, 8), ("cascade_n", 1, 10), ("engage_total", 5, 150), ("prc_count", 1, 30), ("net_gen_n", 1, 5), ("alter_", 1, 5), ("tree_n", 2, 60),
                  ("coffee_trees", 150, 3000), ("land_coffee", 0.5, 6), ("acres", 0.2, 3), ("extent_stump", 20, 800),
                  ("extent_fert", 0.25, 4), ("fert_times", 1, 3), ("yield_change", 100, 2500), ("_km", 0.3, 12),
                  ("land_banana", 0.1, 3), ("frm_land", 0.5, 10), ("livestock_n", 0, 4), ("lvstk_n", 1, 12),
                  ("_u4", 0, 1), ("_4_15", 0, 2), ("_16_30", 0, 1), ("_31_60", 0, 1), ("_61p", 0, 1), ("head_age", 22, 85), ("cc_times", 1, 4), ("cc_plots", 1, 3),
                  ("cc_stems", 1, 40), ("cc_hh_people", 0, 5), ("cc_hh_days", 1, 7), ("cc_hired_n", 1, 6),
                  ("cc_hired_days", 1, 12), ("cc_wage", 800, 2500), ("cc_months", 6, 18), ("banana_plots", 1, 5),
                  ("walk_near", 2, 30), ("walk_far", 10, 90), ("incidence_n", 0, 4),
                  ("bxw_6y_n", 0, 8), ("phone_n", 1, 4), ("training_n", 1, 6), ("training_bxw_n", 1, 5),
                  ("spend_month", 5000, 60000) if ug else ("spend_month", 1000, 15000),
                  ("wtp_amount", 200, 3000), ("stand_value", 1.5, 3.5), ("plt_stand", 200, 2500), ("plt_area", 0.25, 2),
                  ("plt_age", 3, 30)]
        lo, hi = next(((a, b) for k, a, b in ranges if k in name), (0, 20))
        if "year" in name and "years" not in name:  # a calendar year
            lo, hi = 1998, 2024
        for ref in re.findall(r"\. <= \$\{(\w+)\}", cons):  # bounded by an earlier answer
            bound = c.get(ref)
            if isinstance(bound, (int, float)) and bound >= 0:
                hi = min(hi, bound)
                lo = min(lo, hi)
        for _ in range(100):
            if "year" in name and "years" not in name:
                v = r.randint(lo, hi)
            elif lo <= 5 and hi <= 9 and not decimal:  # small rating: lean on engagement
                v = round(r.triangular(lo, hi, lo + (hi - lo) * self.engage))
            elif hi >= 1000:  # money, kilograms, tree counts: skewed, rounded
                digits = -2 if "expend" in name else -3 if hi >= 100000 else -1
                v = round(r.lognormvariate(math.log((lo + hi) / 4 or 1), .7), digits)
                v = int(max(lo, min(hi, v)))
            else:
                v = r.uniform(lo, hi) if decimal else r.randint(lo, hi)
            if decimal and hi < 1000:
                v = round(v, 1)
            if not cons or self.ctx.eval(cons, dot=v):
                return v
        if "-99" in cons:  # e.g. bounded by an earlier "don't know"
            return -99
        raise ValueError(f"no value satisfies {name}: {cons}")

    def text(self, node):
        r, name = self.rng, node["name"]
        c = self.ctx
        if name in ("rsp_name",):
            return f"{self.first} {self.last}"
        if name == "adm_enum_id" and self.team:  # typed name (no roster): one of the project's enumerators
            return r.choice(self.team)
        if name in ("adm_enum_id", "adm_enum_id_oth", "ef1_promoter_name", "ef0_promoter_new", "alter_name",
                    "alter_name_adv", "hhd_head_name", "psf_champion_oth", "scf_champion_oth", "bnf_name"):
            return self.person()
        if name == "use_supported_n_names":  # a few of the farmers supported, with phone numbers
            k = min(3, int(c.get("use_supported_n") or 1))
            return "; ".join(f"{self.person()} {self.phone()}" for _ in range(max(1, k)))
        if name == "rsp_displaced_id":  # made-up refugee ID: individual number format, random digits
            return f"{r.choice(['RN1', 'RN2', 'RN3'])}-{r.randint(1000000, 9999999)}"
        if name == "rsp_displaced_zone":
            return r.choice(SETTLEMENT_ZONES.get(c.get("rsp_displaced_camp"), ["Zone 1"]))
        if name in RED_TEXT and self.code == "RED":
            return r.choice(RED_TEXT[name])
        if name == "prc_detail":  # variety, product or facility names for the practice and crop of this row
            pool = PRC_DETAIL.get(c.get("prc_code"), PRC_DETAIL["other"])
            return r.choice(pool.get(c.get("prc_crop"), sum(pool.values(), [])) if isinstance(pool, dict) else pool)
        if name in ("psf_champion_village", "scf_champion_village"):
            return r.choice(RW_PLACES)
        cons = node["row"].get("constraint", "")
        if "phone" in name or "number" in name or "regex(" in cons:
            p = self.phone()
            return p if not cons or self.ctx.eval(cons, dot=p) else p[1:]  # some forms drop the leading 0
        if name == "rsp_program_id":
            return self.program_id
        if self.country == "UGA":
            m = re.fullmatch(r"adm_adm(\d)", name)
            if m:  # typed below a region or district: its districts, subcounties, then parishes and villages
                parent = str(c.get(f"adm_adm{int(m.group(1)) - 1}")).lower()
                return r.choice(UG_DISTRICTS.get(parent) or UG_SUBCOUNTY.get(parent) or UG_PLACES)
            if name == "rsp_group_name":
                return r.choice(WEST_COOPS if c.get("adm_adm2") in ("kabarole", "kasese", "kamwenge", "kikuube") else UG_COOPS)
        if name == "adm_adm2":
            return r.choice(RW_DISTRICTS.get(c.get("adm_adm1"), sum(RW_DISTRICTS.values(), [])))
        if name in ("adm_adm3", "adm_adm4", "adm_adm5"):
            return r.choice(RW_PLACES)
        pools = {"tree_species": SHADE_TREES, "tree_species_oth": SHADE_TREES, "exp_training_provider": TRAINERS, "exp_adv_other_src": INFO_SOURCES,
                 "sns_encourage": ENCOURAGE, "sns_discourage": DISCOURAGE, "kno_media_station": UG_RADIO,
                 "mon_tool_status": APP_STATUS}
        pools.update({"plt_observation": PLOT_NOTES, "cc_replaced_crop": CROPS_AFTER, "nds_topic": RETREAT_TOPICS,
                      "rsr_icebreakers_oth": ICEBREAKERS})
        if name in pools:
            return r.choice(pools[name])
        if name == "cls_resp_comment" and self.code == "RSR":
            return r.choice(RETREAT_COMMENTS)
        if name.startswith("sns_yield_down"):
            return r.choice(YIELD_DOWN)
        if name == "per_decision_why":
            return r.choice(DECISION_WHY[c.get("pe_adopted") or "yes"])
        if name == "pro_org_name":
            return r.choice(UG_ORGS)
        if name == "pro_org_focus":
            return r.choice(UG_ORG_FOCUS)
        if name == "pro_org_model_which":
            return r.choice(UG_ORG_MODEL)
        if name == "eli_model_complete":
            return r.choice(UG_MODEL_TEXT[c.get("eli_model_element")])
        if name == "eli_item_add_text":
            return r.choice(UG_MODEL_TEXT[c.get("eli_item_add_element")])
        if name.startswith("eli_swot_"):
            return self.swot_pool[name[-1]].pop()
        if name.endswith("_decline"):
            return r.choice(DECLINE)
        if name == "frm_varieties_oth" and self.country == "RWA":
            return r.choice(BANANA_CULTIVARS)
        if name.endswith("_oth"):
            if any(k in name for k in ("source", "place", "who", "aware")):
                return r.choice(OTHER_TEXT)
            return r.choice(OTHER_ANSWER)
        if name == "cls_enum_comment":
            return r.choice(ENUM_COMMENT)
        if name in ("cls_resp_comment",):
            return r.choice(RESP_COMMENT)
        if name == "nds_open":
            return r.choice(NEEDS)
        return r.choice(OTHER_TEXT)

    def geopoint(self):
        lat, lon = (UG_CENTRE.get(self.ctx.get("rsp_displaced_camp"))
                    or UG_CENTRE.get(str(self.ctx.get("adm_adm2")).lower()) or UG_CENTRE.get(self.ctx.get("adm_adm1"))
                    or RW_CENTRE.get(self.ctx.get("adm_adm1"))
                    or COUNTRY_CENTRE[self.country])
        r = self.rng
        return f"{lat + r.uniform(-.15, .15):.6f} {lon + r.uniform(-.15, .15):.6f} {r.uniform(1400, 2100):.1f} {r.uniform(3, 15):.1f}"

    # ---- walk the form
    def fill(self, nodes, choices):
        """Return XML for the nodes, recording answers in the context."""
        out = []
        for node in nodes:
            t, name, row = node["type"], node["name"], node["row"]
            rel = row.get("relevant")
            relevant = not rel or bool(self.ctx.eval(rel))
            if t == "begin_group":
                inner = self.fill(node["children"], choices) if relevant else self.empty(node["children"])
                out.append(f"<{name}>{inner}</{name}>")
            elif t == "begin_repeat":
                if not relevant:
                    continue
                rc = str(row.get("repeat_count") or "")
                n = (int(rc) if rc.isdigit() else int(self.ctx.eval(rc) or 0)) if rc else self.repeat_n(name)
                for i in range(1, n + 1):
                    self.ctx.scopes.append({})
                    saved, self.ctx.pos = self.ctx.pos, i
                    out.append(f"<{name}>{self.fill(node['children'], choices)}</{name}>")
                    self.ctx.pos = saved
                    self.ctx.scopes.pop()
                self.ctx.set(name, n)
            else:
                val = self.answer(node, choices) if relevant else ""
                if name == "ay_area" and self.ctx.get("ay_crop") == "coffee" and val != "":
                    self.ctx.scopes[0]["coffee_area_s1"] = val
                if relevant and val != "":
                    self.ctx.set(name, val)
                out.append(f"<{name}>{escape(str(val))}</{name}>" if val != "" else f"<{name}/>")
        return "".join(out)

    def empty(self, nodes):
        return "".join(f"<{n['name']}>{self.empty(n['children'])}</{n['name']}>" if n["type"] == "begin_group"
                       else "" if n["type"] == "begin_repeat" else f"<{n['name']}/>" for n in nodes)

    def repeat_n(self, name):
        if name.startswith("eli_swot_"):
            return self.rng.randint(2, 4)
        if name == "frm_practice":  # ICT: the practices discussed, crop by crop
            return self.rng.randint(3, 8)
        return self.rng.randint(1, 3)

    def answer(self, node, choices):
        t, row = node["type"], node["row"]
        if t == "note":
            return ""
        if t == "calculate":
            return self.ctx.eval(row["calculation"])
        required = str(row.get("required", "")).lower() in ("yes", "true", "1")
        if t in ("select_one", "select_multiple"):
            opts = choices[node["list"]]
            flt = row.get("choice_filter")
            if flt:  # col=${ref}, optionally "or col=''" (options offered whatever the parent answer)
                m = re.fullmatch(r"\s*(\w+)\s*=\s*\$\{(\w+)\}\s*(or\s+\1\s*=\s*''\s*)?", flt)
                col, ref, any_ok = m.groups()
                want = str(self.ctx.get(ref))
                opts = [o for o in opts if str(o.get(col, "")) == want or (any_ok and not o.get(col))]
                if not opts:
                    return ""
            if t == "select_one":
                return self.pick_one(node, opts)
            return " ".join(self.pick_many(node, opts))
        if t in ("integer", "decimal"):
            if (not required and not node["name"].startswith("hhd_") and node["name"] != "ay_area"
                    and self.rng.random() < .03):  # counts that add up, and coffee's area, stay filled
                return ""
            return self.number(node, t == "decimal")
        if t == "text":
            optional_free = not required and (node["name"].startswith("cls_") or node["name"] in (
                "nds_open", "adm_consent_decline", "pro_org_model_which"))
            if optional_free and self.rng.random() < .55:
                return ""
            return self.text(node)
        if t == "geopoint":
            return self.geopoint() if self.rng.random() < .95 else ""
        if t == "barcode":  # a scanned program ID card
            return f"FP-{self.rng.randint(100000, 999999)}"
        if t == "date":
            return (self.when.date() - datetime.timedelta(days=self.rng.randint(0, 14))).isoformat()
        if t == "start":
            return self.when.isoformat(timespec="milliseconds")
        if t == "end":
            return (self.when + datetime.timedelta(minutes=self.rng.randint(20, 70))).isoformat(timespec="milliseconds")
        if t == "today":
            return self.when.date().isoformat()
        return ""

    def submission(self, uid, version, version_calc, tree, choices):
        self.swot_pool = {k: self.rng.sample(v, len(v)) for k, v in UG_SWOT.items()}
        body = self.fill(tree, choices)
        iid = f"uuid:{uuid.UUID(int=self.rng.getrandbits(128), version=4)}"
        ver = f"<__version__>{version_calc}</__version__>" if version_calc else ""
        return (f'<?xml version="1.0" encoding="UTF-8"?>'
                f'<{uid} xmlns:jr="http://openrosa.org/javarosa" xmlns:orx="http://openrosa.org/xforms" '
                f'id="{uid}" version="{escape(version)}"><formhub><uuid/></formhub>{body}{ver}'
                f'<meta><instanceID>{iid}</instanceID></meta></{uid}>')


# ---------------------------------------------------------------- main

def main():
    args = sys.argv[1:]

    def opt(flag, default):
        return type(default)(args[args.index(flag) + 1]) if flag in args else default

    seed, lo, hi, year = opt("--seed", 2026), opt("--min", 30), opt("--max", 100), opt("--year", 0)
    count, first = opt("--count", 0), opt("--first", 0)
    dry, clear, append = "--dry-run" in args, "--clear" in args, "--append" in args
    values = {str(args[i + 1]) for i, a in enumerate(args) if a in ("--seed", "--min", "--max", "--count", "--first", "--year")}
    only = {a.upper() for a in args if not a.startswith("--") and a not in values}
    rows = [p for p in PROJECTS if p[3]]
    if first:
        rows = [p for p in PROJECTS[:first] if p[3]]
    if only:
        rows = [p for p in rows if p[0] in only]
    if not KOBO_TOKEN or not (KOBO_SUBMIT_TOKEN or dry):
        raise SystemExit("Set KOBO_TOKEN and KOBO_SUBMIT_TOKEN (and KOBO_URL / KC_URL for a server other than "
                         "kf.kobotoolbox.org).")

    session = requests.Session()
    session.headers["Authorization"] = f"Token {KOBO_TOKEN}"
    have = existing_projects(session)
    submitter = requests.Session()
    submitter.headers["Authorization"] = f"Token {KOBO_SUBMIT_TOKEN}"
    for code, _src, name, form, country in rows:
        if name not in have:
            print(f"none   {code}: project '{name}' not found; run deploy_projects.py first")
            continue
        asset = have[name][0]
        uid, existing = asset["uid"], asset.get("deployment__submission_count") or 0
        if existing and not (clear or append or dry):
            print(f"skip   {code}: {existing} submissions already (use --clear or --append)")
            continue
        rng = random.Random(f"{seed}-{code}")
        n = count or rng.randint(lo, hi)
        tree, choices = load_form(os.path.join(EXAMPLES, form))
        version, version_calc = fetch_xform(session, uid)
        enums = [c["name"] for c in choices.get("enumerators", []) if c["name"] != "other"]
        team = rng.sample(enums, min(len(enums), rng.randint(4, 6))) if enums else [
            f"{rng.choice(LAST[country['value']])} {rng.choice(FIRST[country['value']][rng.choice(['female', 'male'])])}"
            for _ in range(rng.randint(4, 6))]  # surname first, as the typed-name forms ask
        if clear and existing and not dry:
            resp = session.delete(f"{KOBO_URL}/api/v2/assets/{uid}/data/bulk/",
                                  json={"payload": {"confirm": True}}, timeout=120)
            resp.raise_for_status()
            print(f"clear  {code}: deleted {existing} submissions")
        outdir = os.path.join(os.getcwd(), "synth_out", code)
        if dry:
            os.makedirs(outdir, exist_ok=True)
        ok = 0
        for i in range(n):
            xml = (Respondent(rng, country["value"], code, team, rng.randrange(PANEL)).interview(year)
                   .submission(uid, version, version_calc, tree, choices))
            if dry:
                with open(os.path.join(outdir, f"{i + 1:03}.xml"), "w") as f:
                    f.write(xml)
                ok += 1
                continue
            resp = submitter.post(f"{KC_URL}/submission", headers={"X-OpenRosa-Version": "1.0"}, timeout=120,
                                files={"xml_submission_file": ("submission.xml", xml.encode(), "text/xml")})
            if resp.status_code not in (201, 202):
                raise SystemExit(f"{code} submission {i + 1} -> {resp.status_code}: {resp.text[:500]}")
            ok += 1
        where = outdir if dry else f"{KOBO_URL}/#/forms/{uid}/data/table"
        print(f"{'wrote' if dry else 'sent'}   {code:4} {ok:3} submissions -> {where}")


if __name__ == "__main__":
    main()
