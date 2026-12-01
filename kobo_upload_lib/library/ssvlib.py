"""ssvlib — shared helpers for building Standardized Survey Vocabulary
question-library blocks as XLSForms.

A module block file is data plus one call:

    from ssvlib import r, c, S, write_block
    SURVEY  = [r("begin_group", "rsp", "Respondent identification"), ..., r("end_group")]
    CHOICES = S["yes_no"] + S["sex"] + [c("role", "farmer", "Farmer"), ...]
    write_block("ssv_rsp_block.xlsx", SURVEY, CHOICES)

Conventions enforced here so module files don't repeat them:
  * English-canonical, language-tagged columns (label::English (en), ...);
    translations are added as parallel columns, never by renaming names.
  * No settings sheet -> KoboToolbox imports the file as a reusable block.
  * Scale library lists (S) are shared so every block codes S1, S4, S9 ...
    identically. Add a scale here, not in a module file.
"""
import os

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

L, H, CM = "label::English (en)", "hint::English (en)", "constraint_message::English (en)"
SURVEY_COLS = ["type", "name", L, H, "required", "relevant", "constraint", CM,
               "appearance", "choice_filter", "repeat_count", "calculation", "default"]
CHOICE_COLS = ["list_name", "name", L, "adm1", "adm2", "adm3", "country", "kpi_codes", "program_codes"]
# country: the EVT location cascade; kpi_codes / program_codes: the PRG cascade (programs offered per KPI, projects per program)

# Kobo metadata every form records: the interview's start and end times and its date.
# The warehouse dates a submission by its interview (start, else today), not by upload.
META = ("start", "end", "today")

# Core fields: without them a form's records drop out of the KPI views or their breakdowns.
# key -> (group the field must sit in, what it is for). The respondent ID is either RSP_ID name.
CORE = {
    "adm_consent": ("adm", "consent question; refused interviews are left out of the KPIs"),
    "adm_adm1": ("adm", "region; the KPIs break down by location"),
    "rsp_sex": ("rsp", "respondent sex; the female shares (KPI 4a, 5a, 6a, 7a) need it"),
    "rsp_id": ("rsp", "respondent ID (rsp_program_id or rsp_roster_id); the KPIs count distinct respondents"),
}
RSP_ID = ("rsp_program_id", "rsp_roster_id")
# v1.2: in an event report (adm_mode event_report) the people are the event's participants, one per
# instance of the EVT participant repeat; their sex and ID sit there instead of in the rsp group.
CORE_ALT_GROUPS = {"rsp_sex": ("evt/evt_participants",), "rsp_id": ("evt/evt_participants",)}
CONSENT_ROWS = ("adm_consent_script", "adm_consent", "adm_consent_decline", "adm_end_declined")
# A form that deliberately goes without a core field says so in a calculate of this name,
# e.g. calculation "'adm_consent'"; the value reaches every submission, so the warehouse
# checks can tell a deliberate exemption from a gap.
EXEMPT = "ssv_exempt"
RSP_ID_HINT = ("The ID from the project register. If the person is on no register, "
               "record their primary phone number, starting with 0.")


def core_problems(rows):
    """Check an XLSForm survey for the CORE fields. `rows` are dicts with type,
    name, required and calculation, from any form (block-built or hand-made).
    Returns a list of problems; empty when the form is fine."""
    exempt, where, path = set(), {}, []
    for row in rows:
        t, name = str(row.get("type") or "").strip().replace(" ", "_"), str(row.get("name") or "").strip()
        if t in ("begin_group", "begin_repeat"):
            path.append(name)
        elif t in ("end_group", "end_repeat"):
            path.pop()
        elif name == EXEMPT:
            exempt = set(str(row.get("calculation") or "").strip("'\" ").split())
        elif name:
            where[name] = ("/".join(path), str(row.get("required") or "").strip().lower() in ("yes", "true", "1"))
    problems = [f"{EXEMPT} names unknown core field(s): {', '.join(sorted(exempt - set(CORE)))}"] if exempt - set(CORE) else []
    for key, (group, purpose) in CORE.items():
        if key in exempt:
            continue
        names = [n for n in (RSP_ID if key == "rsp_id" else (key,)) if n in where]
        if not names:
            problems.append(f"no {key if key != 'rsp_id' else 'rsp_program_id or rsp_roster_id'}: {purpose}")
            continue
        for n in names:
            grp, required = where[n]
            if grp != group and grp not in CORE_ALT_GROUPS.get(key, ()):
                problems.append(f"{n} is in group '{grp or '(top level)'}'; it must be in '{group}'")
            elif not required:
                problems.append(f"{n} is not required")
    return problems

# Reserved codes the vocabulary allows on every numeric question (-97 n/a, -98 refused, -99 don't know)
CODES = ". = -97 or . = -98 or . = -99"


def r(type_, name="", label="", hint="", required="", relevant="", constraint="",
      cmsg="", appearance="", cfilter="", rcount="", calc="", default=""):
    """One survey row. Positional: type, name, label, hint; everything else by keyword."""
    return [type_, name, label, hint, required, relevant, constraint, cmsg,
            appearance, cfilter, rcount, calc, default]


def c(lst, name, label, adm1="", adm2="", adm3="", country="", kpi_codes="", program_codes=""):
    """One choices row; adm1/adm2/adm3, country, kpi_codes and program_codes are the cascade filter columns."""
    return [lst, name, label, adm1, adm2, adm3, country, kpi_codes, program_codes]


def numeric_constraint(lo, hi):
    """Range constraint that also admits the reserved codes, with a matching message."""
    return f"{CODES} or (. >= {lo} and . <= {hi})", f"{lo}-{hi}, or -97 / -98 / -99"


def scale_list(list_name, points):
    """points: iterable of (code, label), highest first as the vocabulary prints them."""
    return [c(list_name, str(code), label) for code, label in points]


# ---- Scale library (subset in use; extend as blocks need them) -------------
S = {
    "yes_no":  [c("yes_no", "yes", "Yes"), c("yes_no", "no", "No")],                       # S1
    "sex":     [c("sex", "female", "Female"), c("sex", "male", "Male")],
    "s4":  scale_list("s4",  [(5, "Very high extent"), (4, "High extent"), (3, "Moderate extent"),
                              (2, "Low extent"), (1, "Very low extent"), (0, "Not at all")]),
    "s8":  scale_list("s8",  [(4, "Very easy"), (3, "Somewhat easy"), (2, "Somewhat difficult"),
                              (1, "Very difficult")]),
    "s9":  scale_list("s9",  [(7, "Daily"), (6, "At least 3 days a week"), (5, "Weekly"), (4, "Every two weeks"),
                              (3, "Monthly"), (2, "Rarely"), (1, "Very rarely"), (0, "Never")]),
    "s17": scale_list("s17", [(0, "0%"), (1, "1-10%"), (2, "11-40%"), (3, "41-60%"),
                              (4, "61-90%"), (5, "91-100%")]),
    "s26": scale_list("s26", [(5, "Very high"), (4, "High"), (3, "Moderate"), (2, "Low"), (1, "Very low")]),
}


def _fill(ws, cols, rows, widths):
    bold = Font(name="Calibri", bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="1D6A4F")
    ws.append(cols)
    for cell in ws[1]:
        cell.font = bold
        cell.fill = head_fill
    for row in rows:
        ws.append(row)
    for line in ws.iter_rows(min_row=2):
        for cell in line:
            cell.font = Font(name="Calibri")
    for i, col in enumerate(cols, 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = widths.get(col, 16)
    ws.freeze_panes = "A2"


EXPORT_LIMIT = 32   # Stata variable-name limit; the vocabulary (section 3.1) keeps every exported column within it


def export_names(survey, choices):
    """Column names a KoboToolbox export produces: one per question, plus
    question_option for every option of a select_multiple."""
    opts = {}
    for ch in choices:
        opts.setdefault(ch[0], []).append(str(ch[1]))
    for row in survey:
        t, name = str(row[0]), row[1]
        if not name or t in ("end_group", "end_repeat", "note"):
            continue
        yield name
        if t.startswith("select_multiple "):
            for code in opts.get(t.split()[1], []):
                yield f"{name}_{code}"


def write_block(path, survey, choices, settings=None):
    """Write survey + choices sheets (no settings sheet: imports as a Kobo block).
    Pass settings={"form_title": ..., "form_id": ..., "version": ...} to write a
    deployable form instead (used by the assembled example forms).
    Refuses duplicate question names; warns about exported column names longer
    than EXPORT_LIMIT."""
    seen = set()
    for row in survey:
        name = row[1]
        if name and row[0] not in ("end_group", "end_repeat"):
            if name in seen:
                raise SystemExit(f"duplicate question name: {name}")
            seen.add(name)
    for col in export_names(survey, choices):
        if len(col) > EXPORT_LIMIT:
            print(f"  warning: exported column '{col}' is {len(col)} characters (limit {EXPORT_LIMIT})")
    wb = Workbook()
    ws = wb.active
    ws.title = "survey"
    _fill(ws, SURVEY_COLS, survey, {L: 60, H: 50, "relevant": 34, "constraint": 28, CM: 24, "name": 22, "type": 22})
    ws = wb.create_sheet("choices")
    _fill(ws, CHOICE_COLS, choices, {L: 32, "list_name": 14, "name": 18})
    if settings:
        ws = wb.create_sheet("settings")
        cols = list(settings.keys())
        _fill(ws, cols, [[settings[k] for k in cols]], {})
    wb.save(path)
    print(f"written {path} ({len(survey)} survey rows, {len(choices)} choices)")


# ---- Assembling a deployable form from blocks --------------------------------
BLOCKS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vocabulary", "pilot", "library-blocks-v1.2")   # the pilot blocks the older example forms were built from


def load_block(stem, blocks_dir=None):
    """Read one block file (e.g. '01_ssv_adm') back into survey/choices row lists."""
    wb = load_workbook(os.path.join(blocks_dir or BLOCKS_DIR, f"{stem}_block.xlsx"))
    survey = [list(x) for x in wb["survey"].iter_rows(min_row=2, values_only=True)]
    fix = lambda row, n: [("" if v is None else v) for v in row][:n] + [""] * (n - len(row))
    # choices are read by column NAME: blocks have different filter columns (adm1.., country, kpi_codes, program_codes)
    head = [str(h or "").strip() for h in next(wb["choices"].iter_rows(max_row=1, values_only=True))]
    head = [L if h == "label" else h for h in head]                      # untranslated blocks (v1.3) head it "label"
    choices = [[("" if d.get(col) is None else d.get(col)) for col in CHOICE_COLS]
               for d in (dict(zip(head, row)) for row in wb["choices"].iter_rows(min_row=2, values_only=True))]
    return [fix(x, len(SURVEY_COLS)) for x in survey], choices


def assemble_form(order, out, settings, drop=(), replace_lists=None, extensions=None,
                  extension_choices=(), relabel=None, rehint=None, constraint_edits=None,
                  relevant_edits=None, group_labels=None, gate="${adm_consent}='yes'",
                  set_cols=None, move=None, blocks_dir=None, exempt=None):
    """Do in code what a form designer does in the KoboToolbox builder:
    load the blocks in `order`, drop question names in `drop` (a dropped
    begin_repeat drops the whole repeat group), replace whole
    choice lists (`replace_lists`: list_name -> [(name, label[, adm1, adm2, adm3])]),
    insert study questions after a named block question (`extensions`:
    after_name -> [rows]), reword labels/hints/constraints/relevance, gate every
    group after the first on consent, relabel groups, prune unused lists, and
    write a form with a settings sheet. `set_cols` (name -> {column: value})
    sets any other survey column (default, required, appearance ...); `move`
    (name -> after_name) reorders a question inside its group. Hints that only
    carry vocabulary provenance ("Sources: ...") are cleared. Every form opens
    with the start, end and today metadata (META), which the warehouse uses as
    the interview date.

    The CORE fields are kept even when `drop` names them, and made required:
    consent (with its script and refusal rows), adm_adm1, rsp_sex and a
    respondent ID (rsp_program_id unless the form keeps rsp_roster_id). A form
    that deliberately goes without one passes `exempt` (core key -> reason);
    the keys are written to the EXEMPT calculate. The build stops if a core
    field is still missing. Returns the survey rows written."""
    exempt = exempt or {}
    unknown = set(exempt) - set(CORE)
    if unknown:
        raise SystemExit(f"exempt names unknown core field(s): {', '.join(sorted(unknown))}")
    keep = set()
    if "adm_consent" not in exempt:
        keep.update(CONSENT_ROWS)
    keep.update(k for k in ("adm_adm1", "rsp_sex") if k not in exempt)
    if "rsp_id" not in exempt and all(n in drop for n in RSP_ID):
        keep.add("rsp_program_id")
    drop = set(drop) - keep
    if "adm_consent" in exempt:              # v1.3+: consent to audio recording hangs on adm_consent
        drop.add("adm_consent_record")
    make_required = {"adm_adm1", "rsp_sex", *RSP_ID} - set(exempt)
    replace_lists, extensions = replace_lists or {}, extensions or {}
    set_cols, move = set_cols or {}, move or {}
    relabel, rehint = relabel or {}, rehint or {}
    constraint_edits, relevant_edits, group_labels = constraint_edits or {}, relevant_edits or {}, group_labels or {}
    survey, choices, seen_lists, first_group = [r(t, t) for t in META], [], set(), True
    if exempt:
        survey.append(r("calculate", EXEMPT, calc="'" + " ".join(sorted(exempt)) + "'"))
        for key, why in sorted(exempt.items()):
            print(f"  exempt from {key}: {why}")
    for stem in order:
        s_rows, c_rows = load_block(stem, blocks_dir)
        skipping_repeat = False
        for row in s_rows:
            t, name = row[0], row[1]
            if skipping_repeat:                      # a dropped repeat group: skip to its end_repeat
                if t == "end_repeat":
                    skipping_repeat = False
                continue
            if name in drop:
                if t == "begin_repeat":
                    skipping_repeat = True
                continue
            if t == "begin_group":
                if not first_group and gate:
                    row[5] = gate
                first_group = False
                row[2] = group_labels.get(name, row[2])
            if t == "begin_repeat":
                row[2] = relabel.get(name, row[2])
            if name in relabel:
                row[2] = relabel[name]
            if name in rehint:
                row[3] = rehint[name]
            elif isinstance(row[3], str) and row[3].startswith("Sources:"):
                row[3] = ""
            if name in constraint_edits:
                row[6], row[7] = constraint_edits[name]
            if name in relevant_edits:
                row[5] = relevant_edits[name]
            if name in make_required:
                row[4] = "yes"
            if name == "rsp_program_id" and not row[3]:
                row[3] = RSP_ID_HINT
            for col, val in set_cols.get(name, {}).items():
                row[SURVEY_COLS.index(col)] = val
            survey.append(row)
            if name in extensions:
                survey.extend(extensions[name])
        for ch in c_rows:
            lst = ch[0]
            if lst in replace_lists:
                if lst not in seen_lists:
                    seen_lists.add(lst)
                    for opt in replace_lists[lst]:
                        choices.append(c(lst, *opt))
                continue
            choices.append(ch)
    for name, after in move.items():
        row = next(x for x in survey if x[1] == name)
        survey.remove(row)
        survey.insert(next(i for i, x in enumerate(survey) if x[1] == after) + 1, row)
    for lst, opts in replace_lists.items():          # lists no block carried
        if lst not in seen_lists:
            choices.extend(c(lst, *opt) for opt in opts)
    choices += list(extension_choices)
    used = {row[0].split()[1] for row in survey if row[0].startswith("select_")}
    seen, uniq = set(), []
    for ch in choices:
        if ch[0] in used and (ch[0], ch[1]) not in seen:
            seen.add((ch[0], ch[1]))
            uniq.append(ch)
    cols = ("type", "name", "label", "hint", "required", "relevant", "constraint", "cmsg",
            "appearance", "choice_filter", "repeat_count", "calculation")
    problems = core_problems([dict(zip(cols, row)) for row in survey])
    if problems:
        raise SystemExit(f"{out}: core fields missing\n  " + "\n  ".join(problems))
    write_block(out, survey, uniq, settings=settings)
    qs = [x for x in survey if x[0] not in ("begin_group", "end_group", "begin_repeat", "end_repeat", "note", "calculate", *META)]
    print(f"{len(qs)} questions in {sum(1 for x in survey if x[0] == 'begin_group')} module groups")
    return survey
