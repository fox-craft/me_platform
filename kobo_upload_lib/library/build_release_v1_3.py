#!/usr/bin/env python3
"""Build the Standardized Survey Vocabulary v1.3 Question Library blocks from the released v1.2 ones.

v1.3 asks the same questions as v1.2: same names, codes, lists and logic. The one change is that the blocks are
UNTRANSLATED: their text columns are `label`, `hint` and `constraint_message`, not `label::English (en)` etc.

Why: a new FormBuilder survey has no named language. KoboToolbox 2.026.37, adding a block that names its
language to such a survey, gives the survey two languages, one of them unnamed, and then refuses to open or
preview it ("There is an unnamed translation in your form definition").

The other side: do not add v1.3 blocks to a form that HAS a named language (Manage translations shows a name
next to DEFAULT); the same KoboToolbox version then produces the same error.

(Not to be confused with build_blocks_v1_3.py, the unreleased pilot that v1.2 was built from.)

Usage (from library/):  python3 build_release_v1_3.py
After a change to v1.2 (including block 27 PRG: export_prg_options.py, build_prg_block.py), run it again.
Writes ../vocabulary/v1.3/{library-blocks/*.xlsx, vocabulary.json, crosswalk.csv, views.sql}.
CHANGELOG.md and README.md in library-blocks/ are hand-written.
"""
import glob
import json
import os
import re
import shutil

from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB_DIR = os.path.join(HERE, "..", "vocabulary")
SRC = os.path.join(VOCAB_DIR, "v1.2")
OUT = os.path.join(VOCAB_DIR, "v1.3")
VERSION = "1.3.0"
LANG = "::English (en)"
HEADER = re.compile(r"Standardized Survey Vocabulary v1\.2(\.0)?(?= — Module)")


def convert(src, dst):
    wb = load_workbook(src)
    for ws in wb:
        for cell in ws[1]:
            head = str(cell.value or "")
            if head.endswith(LANG):
                cell.value = head[: -len(LANG)]
            elif "::" in head:
                raise SystemExit(f"{src}: column '{head}' is in another language; v1.3 blocks are untranslated")
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if cell.value == "'1.2.0'":                  # adm_ssv_version, stamped on every submission
                    cell.value = f"'{VERSION}'"
                elif isinstance(cell.value, str):
                    cell.value = HEADER.sub(f"Standardized Survey Vocabulary v{VERSION}", cell.value)
    wb.save(dst)


def main():
    blocks = os.path.join(OUT, "library-blocks")
    os.makedirs(blocks, exist_ok=True)
    files = sorted(glob.glob(os.path.join(SRC, "library-blocks", "*_block.xlsx")))
    for f in files:
        convert(f, os.path.join(blocks, os.path.basename(f)))
    with open(os.path.join(SRC, "vocabulary.json"), encoding="utf-8") as fh:
        vocab = json.load(fh)
    vocab["vocabulary"] = VERSION
    with open(os.path.join(OUT, "vocabulary.json"), "w", encoding="utf-8") as fh:
        json.dump(vocab, fh, ensure_ascii=False, indent=1)
    for name in ("crosswalk.csv", "views.sql"):            # no path, name or type changed
        shutil.copyfile(os.path.join(SRC, name), os.path.join(OUT, name))
    print(f"vocabulary/v1.3: {len(files)} untranslated blocks, vocabulary.json, crosswalk.csv, views.sql")


if __name__ == "__main__":
    main()
