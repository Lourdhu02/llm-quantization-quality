from dataclasses import dataclass
from pathlib import Path

from quantkld.errors import IntegrityError
from quantkld.report.site import render_html
from quantkld.report.tables import markdown_report, table_rows
from quantkld.report.validate import ResultRecord, load_result_file

MARKDOWN_NAME = "results.md"
HTML_NAME = "index.html"


@dataclass(frozen=True)
class BuiltReport:
    results: int
    rows: int
    markdown: Path
    html: Path


def load_results(results_dir: Path) -> list[ResultRecord]:
    if not results_dir.is_dir():
        raise IntegrityError(f"results directory {results_dir} does not exist")
    records: list[ResultRecord] = []
    failures: list[str] = []
    for path in sorted(results_dir.rglob("*.json")):
        try:
            records.append(load_result_file(path)[1])
        except IntegrityError as error:
            failures.append(f"{path.relative_to(results_dir).as_posix()}: {error}")
    if failures:
        raise IntegrityError("invalid result files:\n" + "\n".join(failures))
    return records


def build_report(results_dir: Path, out_dir: Path) -> BuiltReport:
    records = load_results(results_dir)
    rows = table_rows(records)
    out_dir.mkdir(parents=True, exist_ok=True)
    markdown = out_dir / MARKDOWN_NAME
    html = out_dir / HTML_NAME
    markdown.write_bytes(markdown_report(rows).encode("utf-8"))
    html.write_bytes(render_html(rows).encode("utf-8"))
    return BuiltReport(results=len(records), rows=len(rows), markdown=markdown, html=html)
