from typing import Any

SUMMARY_COLUMNS = (
    "Group",
    "Positions",
    "Mean KLD",
    "95% CI",
    "KLD p99",
    "Top-1",
    "PPL ratio",
    "Coverage",
)


def summary_row(name: str, metrics: dict[str, Any]) -> list[str]:
    low, high = metrics["mean_kld_ci95"]
    ppl = metrics["ppl_ratio"]
    return [
        name,
        str(metrics["positions"]),
        f"{metrics['mean_kld']:.5f}",
        f"{low:.5f} to {high:.5f}",
        f"{metrics['kld_p99']:.4f}",
        f"{metrics['top1_agreement']:.2%}",
        "n/a" if ppl is None else f"{ppl:.4f}",
        f"{metrics['coverage']:.2%}",
    ]


def format_summary(result: dict[str, Any]) -> str:
    metrics = result["metrics"]
    rows = [summary_row(group, values) for group, values in metrics["groups"].items()]
    rows.append(summary_row("overall", metrics["overall"]))
    widths = [
        max(len(column), *(len(row[index]) for row in rows))
        for index, column in enumerate(SUMMARY_COLUMNS)
    ]
    lines = [
        "  ".join(cell.ljust(width) for cell, width in zip(SUMMARY_COLUMNS, widths, strict=True)),
        "  ".join("-" * width for width in widths),
    ]
    lines += [
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True))
        for row in rows
    ]
    status = "valid" if result["valid"] else "not valid"
    if result["partial"]:
        status += ", partial"
    lines.append("")
    lines.append(f"k={result['k']}  run: {status}  noise floor: {noise_floor_text(result)}")
    lines += [f"problem: {problem}" for problem in result["problems"]]
    return "\n".join(lines) + "\n"


def noise_floor_text(result: dict[str, Any]) -> str:
    inside = result["inside_noise_floor"]
    if inside is None:
        return "not measured at this k"
    return "indistinguishable from reference" if inside else "outside"
