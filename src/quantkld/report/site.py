from collections.abc import Sequence
from html import escape

from quantkld.report.tables import COLUMNS, TABLE_NOTE, TableRow

STYLE = (
    "body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.4;color:#1b1b1b}"
    "table{border-collapse:collapse;font-size:0.9rem}"
    "th,td{border:1px solid #c8c8c8;padding:0.3rem 0.5rem;text-align:left}"
    "th{background:#f0f0f0}"
    "td.number{text-align:right;font-variant-numeric:tabular-nums}"
)
NUMBER_COLUMNS = frozenset({5, 6, 7, 8, 9, 10})


def render_row(row: TableRow) -> str:
    cells = []
    for index, cell in enumerate(row.cells()):
        css = ' class="number"' if index in NUMBER_COLUMNS else ""
        cells.append(f"<td{css}>{escape(cell)}</td>")
    return "<tr>" + "".join(cells) + "</tr>"


def render_html(rows: Sequence[TableRow]) -> str:
    header = "".join(f"<th>{escape(column)}</th>" for column in COLUMNS)
    body = "\n".join(render_row(row) for row in rows)
    table = (
        f"<table>\n<thead><tr>{header}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table>"
        if rows
        else "<p>No results yet.</p>"
    )
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>LLM quantisation quality results</title>\n"
        f"<style>{STYLE}</style>\n</head>\n<body>\n"
        "<h1>LLM quantisation quality results</h1>\n"
        f"<p>{escape(TABLE_NOTE)}</p>\n{table}\n</body>\n</html>\n"
    )
