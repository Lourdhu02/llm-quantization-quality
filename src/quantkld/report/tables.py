from collections.abc import Sequence
from dataclasses import dataclass

from quantkld.report.validate import ResultRecord

TABLE_NOTE = (
    "Mean KLD is the distance of each quant's next-token probabilities from the full-precision "
    "reference: top-k KL divergence with a tail bucket, in nats, a lower bound on full KLD. "
    "It is not a task score. Rows are compared only at the same k and prompt-set version."
)
COLUMNS = (
    "Model",
    "Quant",
    "Format",
    "Server",
    "Prompt set",
    "k",
    "Mean KLD (95% CI)",
    "KLD p99",
    "Top-1",
    "PPL ratio",
    "Coverage",
    "Noise floor",
    "Status",
)


@dataclass(frozen=True)
class TableRow:
    record: ResultRecord
    status: str

    def cells(self) -> list[str]:
        record = self.record
        ppl = "n/a" if record.ppl_ratio is None else f"{record.ppl_ratio:.4f}"
        return [
            record.model_id,
            record.quant_source,
            record.quant_format,
            f"{record.server_name} {record.server_version}",
            record.prompt_set,
            str(record.k),
            f"{record.mean_kld:.5f} ({record.ci_low:.5f} to {record.ci_high:.5f})",
            f"{record.kld_p99:.4f}",
            f"{record.top1_agreement:.2%}",
            ppl,
            f"{record.coverage:.2%}",
            noise_floor_label(record),
            self.status,
        ]


def noise_floor_label(record: ResultRecord) -> str:
    if record.inside_noise_floor is None:
        return "not measured"
    if record.inside_noise_floor:
        return "indistinguishable from reference"
    return "outside"


def comparable_key(record: ResultRecord) -> tuple[str, ...]:
    return (
        record.manifest_sha256,
        record.quant_format,
        record.quant_source,
        str(record.k),
    )


def intervals_overlap(first: ResultRecord, second: ResultRecord) -> bool:
    return first.ci_low <= second.ci_high and second.ci_low <= first.ci_high


def reproduced(record: ResultRecord, others: Sequence[ResultRecord]) -> bool:
    if not record.noise_floor_measured:
        return False
    return any(
        other is not record
        and other.submitter != record.submitter
        and comparable_key(other) == comparable_key(record)
        and intervals_overlap(record, other)
        for other in others
    )


def table_rows(records: Sequence[ResultRecord]) -> list[TableRow]:
    shown = [
        record
        for record in records
        if record.status != "retracted" and record.valid and not record.partial
    ]
    rows = [
        TableRow(
            record=record,
            status=(
                "reproduced"
                if record.status == "submitted" and reproduced(record, shown)
                else record.status
            ),
        )
        for record in shown
    ]
    return sorted(
        rows,
        key=lambda row: (
            row.record.model_id,
            row.record.k,
            row.record.mean_kld,
            row.record.quant_source,
        ),
    )


def markdown_cell(text: str) -> str:
    cleaned = " ".join(text.split())
    for character, replacement in (("|", "\\|"), ("<", "&lt;"), (">", "&gt;")):
        cleaned = cleaned.replace(character, replacement)
    return cleaned


def markdown_table(rows: Sequence[TableRow]) -> str:
    lines = [
        "| " + " | ".join(COLUMNS) + " |",
        "|" + "|".join("---" for _ in COLUMNS) + "|",
    ]
    lines += ["| " + " | ".join(markdown_cell(cell) for cell in row.cells()) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def markdown_report(rows: Sequence[TableRow]) -> str:
    if not rows:
        return f"# Results\n\n{TABLE_NOTE}\n\nNo results yet.\n"
    return f"# Results\n\n{TABLE_NOTE}\n\n{markdown_table(rows)}"
