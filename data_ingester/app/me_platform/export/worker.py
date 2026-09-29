"""Render a table the API has already scoped into xlsx, pdf, sav or dta.

The worker decides nothing about who may see what. It is handed a table the API
built from `auth.covered_projects`, and everything that makes an export an
export — the filters, the export right, the row set — happened in Swift before
this process started (`api/Sources/App/RoutesExport.swift`). Keeping the
decision on one side of the pipe is the point: a format is a rendering, never a
second route to the data.

    api  --stdin JSON-->  worker --format xlsx --out FILE  --bytes-->  api

The spec on stdin is

    {"title": str, "subtitle": str, "sheet": str,
     "columns": [{"name": str, "label": str, "type": "text|integer|number"}],
     "rows": [[value | null, ...], ...]}

CSV is deliberately absent: Swift writes it itself, so the commonest export
needs no interpreter at all and cannot fail because a venv moved.
"""

from __future__ import annotations

import argparse
import json
import sys

FORMATS = ("xlsx", "pdf", "sav", "dta")

# A PDF is a report, not a data file. Past this many rows it stops being
# readable and starts being a way to make a 400-page attachment, so it is
# truncated with the truncation said out loud on the page.
PDF_ROW_LIMIT = 1500


def read_spec(stream) -> dict:
    spec = json.load(stream)
    for key in ("columns", "rows"):
        if key not in spec:
            raise SystemExit(f"export spec is missing {key!r}")
    return spec


def labels(spec: dict) -> list[str]:
    return [column.get("label") or column["name"] for column in spec["columns"]]


def names(spec: dict) -> list[str]:
    return [column["name"] for column in spec["columns"]]


def types(spec: dict) -> list[str]:
    return [column.get("type", "text") for column in spec["columns"]]


def write_xlsx(spec: dict, out: str) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = (spec.get("sheet") or "export")[:31]

    sheet["A1"] = spec.get("title", "")
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = spec.get("subtitle", "")
    sheet["A2"].font = Font(size=10, color="666666")

    header_row = 4
    for index, label in enumerate(labels(spec), start=1):
        cell = sheet.cell(row=header_row, column=index, value=label)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(vertical="bottom", wrap_text=True)

    column_types = types(spec)
    for offset, row in enumerate(spec["rows"], start=header_row + 1):
        for index, value in enumerate(row, start=1):
            cell = sheet.cell(row=offset, column=index, value=value)
            if value is not None and column_types[index - 1] in ("integer", "number"):
                cell.number_format = "#,##0" if column_types[index - 1] == "integer" else "#,##0.00"

    # Wide enough to read without hiding a long id behind ####.
    for index, label in enumerate(labels(spec), start=1):
        widest = len(label)
        for row in spec["rows"]:
            value = row[index - 1]
            if value is not None:
                widest = max(widest, len(str(value)))
        sheet.column_dimensions[get_column_letter(index)].width = min(max(widest + 2, 10), 46)

    sheet.freeze_panes = sheet.cell(row=header_row + 1, column=1)
    sheet.auto_filter.ref = (
        f"A{header_row}:{get_column_letter(len(spec['columns']))}"
        f"{header_row + len(spec['rows'])}"
    )
    workbook.save(out)


def write_pdf(spec: dict, out: str) -> None:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    styles = getSampleStyleSheet()
    cell_style = ParagraphStyle(
        "cell", parent=styles["BodyText"], fontSize=7, leading=9, alignment=TA_LEFT
    )
    number_style = ParagraphStyle("number", parent=cell_style, alignment=TA_RIGHT)
    header_style = ParagraphStyle("head", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)
    header_number_style = ParagraphStyle("head_number", parent=header_style, alignment=TA_RIGHT)

    # Figures right-align, in the header too, so a column of them reads as a
    # column; this file goes in front of a client.
    numeric = [kind in ("integer", "number") for kind in types(spec)]
    cell_styles = [number_style if is_number else cell_style for is_number in numeric]
    header_styles = [header_number_style if is_number else header_style for is_number in numeric]

    rows = spec["rows"]
    truncated = len(rows) > PDF_ROW_LIMIT
    shown = rows[:PDF_ROW_LIMIT]

    data = [[Paragraph(label, style) for label, style in zip(labels(spec), header_styles)]]
    for row in shown:
        data.append([
            Paragraph("" if value is None else str(value), style)
            for value, style in zip(row, cell_styles)
        ])

    document = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
        title=spec.get("title", "export"),
        author="IITA M&E platform",
    )
    available = document.width
    column_width = available / max(len(spec["columns"]), 1)

    story = [
        Paragraph(spec.get("title", ""), styles["Heading2"]),
        Paragraph(spec.get("subtitle", ""), ParagraphStyle(
            "sub", parent=styles["BodyText"], fontSize=8, textColor=colors.HexColor("#666666"))),
        Spacer(1, 6),
    ]
    table = Table(data, colWidths=[column_width] * len(spec["columns"]), repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#33475b")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6f8")]),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(table)
    if truncated:
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"Showing the first {PDF_ROW_LIMIT:,} of {len(rows):,} rows. "
            "Take the .xlsx or .csv export for the whole set.",
            ParagraphStyle("note", parent=styles["BodyText"], fontSize=8,
                           textColor=colors.HexColor("#b03030"))))
    document.build(story)


def frame(spec: dict):
    """The table as a typed DataFrame — pyreadstat writes from one of these."""
    import pandas

    columns = {}
    for index, (name, kind) in enumerate(zip(names(spec), types(spec))):
        values = [row[index] for row in spec["rows"]]
        if kind == "integer":
            columns[name] = pandas.Series(values, dtype="Int64")
        elif kind == "number":
            columns[name] = pandas.Series(values, dtype="float64")
        else:
            columns[name] = pandas.Series(["" if v is None else str(v) for v in values], dtype="object")
    return pandas.DataFrame(columns, columns=names(spec))


def write_sav(spec: dict, out: str) -> None:
    import pyreadstat

    pyreadstat.write_sav(
        frame(spec), out,
        column_labels=labels(spec),
        file_label=spec.get("title", "")[:64],
    )


def write_dta(spec: dict, out: str) -> None:
    import pyreadstat

    # Stata release 15 — the default, and the first family that is UTF-8
    # throughout; the programme and project names here are not all ASCII.
    pyreadstat.write_dta(
        frame(spec), out,
        column_labels=labels(spec),
        file_label=spec.get("title", "")[:80],
        version=15,
    )


WRITERS = {"xlsx": write_xlsx, "pdf": write_pdf, "sav": write_sav, "dta": write_dta}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--format", required=True, choices=FORMATS)
    parser.add_argument("--out", required=True, help="file to write; the caller owns it")
    parser.add_argument("--spec", help="read the table from this file instead of stdin")
    arguments = parser.parse_args(argv)

    if arguments.spec:
        with open(arguments.spec, encoding="utf-8") as handle:
            spec = read_spec(handle)
    else:
        spec = read_spec(sys.stdin)

    WRITERS[arguments.format](spec, arguments.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
