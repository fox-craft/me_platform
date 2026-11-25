#!/usr/bin/env python3
"""Extract the module variable tables and the scale library from the
Standardized Survey Vocabulary .docx into the JSON that build_all_blocks.py
reads. Re-run whenever the vocabulary document changes; never edit the JSON
by hand.

Usage:  python3 extract_vocab.py <vocabulary.docx> <version> <out.json>
        e.g. python3 extract_vocab.py ../../docs/Standardized_Survey_Vocabulary_v1.2.docx 1.2 vocabulary_v1.2.json
Requires python-docx.
"""
import json
import re
import sys

import docx


def extract(path, version):
    d = docx.Document(path)
    modules, scales, cur, ti, order = [], [], None, 0, 0
    for el in d.element.body.iterchildren():
        tag = el.tag.split("}")[1]
        if tag == "p":
            t = "".join(x.text or "" for x in el.iter() if x.tag.endswith("}t")).strip()
            m = re.match(r"Module (\w+) — (.+?) \(prefix (\w+)\)", t)
            if m:                                   # a module heading opens a module
                order += 1
                cur = {"order": order, "code": m.group(1), "title": m.group(2), "prefix": m.group(3), "vars": []}
                modules.append(cur)
            elif t.startswith("6. "):               # section 6 (template) closes the module list
                cur = None
        elif tag == "tbl":
            tb = d.tables[ti]
            ti += 1
            head = [c.text.strip() for c in tb.rows[0].cells]
            if head[0] == "ID" and head[1] == "Scale":
                for row in tb.rows[1:]:
                    c = [x.text.strip() for x in row.cells]
                    scales.append({"id": c[0], "name": c[1], "coding": c[2]})
            elif head[0] == "Variable" and cur is not None:
                for row in tb.rows[1:]:
                    cur["vars"].append([x.text.strip() for x in row.cells][:4])
    return {"vocabulary": version, "modules": modules, "scales": scales}


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    json.dump(extract(sys.argv[1], sys.argv[2]), open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
