import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from quantkld.compare import score_replies
from quantkld.errors import IntegrityError
from quantkld.fingerprint import NoiseFloor, read_fingerprint, write_fingerprint
from quantkld.report import (
    RunMetadata,
    build_report,
    build_result,
    format_summary,
    load_result_file,
    markdown_report,
    missing_metadata,
    parse_result,
    result_file_name,
    submission_problems,
    table_rows,
    write_result,
)
from quantkld.report.result import slug
from tests.quant_replies import replies_for
from tests.synthetic import make_manifest, make_reference

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
METADATA = RunMetadata(
    measured="2026-12-20",
    quant_format="AWQ",
    quant_source="example-org/Synthetic-AWQ@abc123",
    quant_settings={"bits": "4", "group_size": "128"},
    server_settings={"kv_cache_dtype": "auto"},
    server_version="0.35.0",
    hardware="synthetic accelerator",
    submitter="example-user",
)


def make_result(
    tmp_path: Path,
    noise: float = 0.3,
    metadata: RunMetadata = METADATA,
    noise_floor: NoiseFloor | None = None,
) -> dict[str, Any]:
    reference = make_reference(prompt_count=4, length=10)
    manifest = make_manifest(reference.records)
    if noise_floor is not None:
        manifest = manifest.with_noise_floor(noise_floor)
    directory = tmp_path / f"fp-{sum(1 for _ in tmp_path.iterdir())}"
    write_fingerprint(directory, manifest, reference.records)
    fingerprint = read_fingerprint(directory)
    comparison = score_replies(fingerprint.records, replies_for(reference, noise), k=20)
    return build_result(
        fingerprint, comparison, "vllm", "prompt", metadata, [], {"tokenizer": "matched"}
    )


def test_result_has_required_fields_and_validates_against_the_schema(tmp_path: Path) -> None:
    result = make_result(tmp_path)
    schema = json.loads((SCHEMAS / "result-0.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(result, schema)
    record = parse_result(result)
    assert record.quant_format == "AWQ"
    assert record.k == 20
    assert record.prompt_set == "example-1"
    assert submission_problems(record) == []
    assert result["quant"]["id"] == "synthetic-awq"


def test_manifest_validates_against_the_schema(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=2, length=6)
    write_fingerprint(tmp_path / "fp", make_manifest(reference.records), reference.records)
    manifest = json.loads((tmp_path / "fp" / "manifest.json").read_text(encoding="utf-8"))
    schema = json.loads(
        (SCHEMAS / "fingerprint-manifest-0.schema.json").read_text(encoding="utf-8")
    )
    jsonschema.validate(manifest, schema)


def test_file_name_follows_the_naming_rule(tmp_path: Path) -> None:
    result = make_result(tmp_path)
    assert result_file_name(result) == "synthetic__awq__synthetic-awq__vllm__2026-12-20.json"
    path = write_result(result, tmp_path / "results")
    assert path.name == result_file_name(result)
    data, record = load_result_file(path)
    assert data == result
    assert record.submitter == "example-user"
    renamed = path.with_name("other.json")
    path.rename(renamed)
    with pytest.raises(IntegrityError, match="should be named"):
        load_result_file(renamed)


def test_slug() -> None:
    assert slug("Qwen/Qwen3-32B-AWQ") == "qwen-qwen3-32b-awq"
    assert slug(None) == "unknown"
    assert slug("***") == "unknown"


def test_missing_metadata_is_listed() -> None:
    assert missing_metadata(METADATA) == []
    assert missing_metadata(RunMetadata(measured="2026-12-20")) == [
        "quant format",
        "quant source",
        "server version",
        "hardware",
        "submitter",
    ]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda data: data.update(kind="other"), "kind"),
        (lambda data: data.update(result_format="1.0"), "not supported"),
        (lambda data: data.update(status="great"), "status"),
        (lambda data: data.update(status="retracted"), "retraction_reason"),
        (lambda data: data["quant"].update(format="EXL3"), "format"),
        (lambda data: data.update(k=65), "k_ref"),
        (lambda data: data.update(valid=False), "valid"),
        (lambda data: data.update(measured="20 December"), "ISO date"),
        (lambda data: data["server"].update(settings={"url": "http://10.0.0.1:8000"}), "URL"),
        (lambda data: data.update(hardware="C:\\Users\\someone"), "local path"),
        (lambda data: data["metrics"]["overall"].update(coverage=1.5), "between 0 and 1"),
        (lambda data: data["metrics"]["overall"].update(mean_kld_ci95=[0.2, 0.1]), "ordered"),
    ],
)
def test_invalid_results_are_rejected(tmp_path: Path, change: Any, message: str) -> None:
    result = make_result(tmp_path)
    change(result)
    with pytest.raises(IntegrityError, match=message):
        parse_result(result)


def test_partial_and_invalid_runs_cannot_be_submitted(tmp_path: Path) -> None:
    result = make_result(tmp_path)
    result.update(partial=True, valid=False, problems=["coverage: low"])
    assert submission_problems(parse_result(result)) == [
        "the run is marked invalid",
        "partial runs cannot be submitted",
    ]


def noise_floor() -> NoiseFloor:
    return NoiseFloor(
        k=20,
        mean_kld=0.0,
        ci_low=0.0,
        ci_high=0.001,
        server="vllm",
        server_version="0.35.0",
        measured="2026-12-20",
    )


def test_table_hides_retracted_partial_and_invalid_rows(tmp_path: Path) -> None:
    good = parse_result(make_result(tmp_path, noise=0.2))
    worse = parse_result(make_result(tmp_path, noise=0.8))
    retracted_data = make_result(tmp_path, noise=0.5)
    retracted_data.update(status="retracted", retraction_reason="wrong quant file")
    partial_data = make_result(tmp_path, noise=0.6)
    partial_data.update(partial=True)
    rows = table_rows([worse, parse_result(retracted_data), parse_result(partial_data), good])
    assert [row.record for row in rows] == [good, worse]
    assert {row.status for row in rows} == {"submitted"}


def test_reproduced_needs_a_noise_floor_and_a_second_submitter(tmp_path: Path) -> None:
    other = RunMetadata(**{**METADATA.__dict__, "submitter": "second-user"})
    first = parse_result(make_result(tmp_path, noise=0.3, noise_floor=noise_floor()))
    second = parse_result(
        make_result(tmp_path, noise=0.3, metadata=other, noise_floor=noise_floor())
    )
    assert {row.status for row in table_rows([first, second])} == {"reproduced"}
    without_floor = parse_result(make_result(tmp_path, noise=0.3, metadata=other))
    assert {row.status for row in table_rows([first, without_floor])} == {"submitted"}


def test_markdown_cells_are_escaped(tmp_path: Path) -> None:
    data = make_result(tmp_path)
    data["quant"]["source"] = "org/name|<b>bold</b>"
    report = markdown_report(table_rows([parse_result(data)]))
    assert "org/name\\|&lt;b&gt;bold&lt;/b&gt;" in report
    assert "lower bound" in report
    assert "not a task score" in report


def test_build_report_writes_markdown_and_html(tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    data = make_result(tmp_path)
    data["quant"]["source"] = "org/<script>x</script>"
    data["quant"]["id"] = "x"
    write_result(data, results_dir / "synthetic@example-1")
    built = build_report(results_dir, tmp_path / "site")
    assert (built.results, built.rows) == (1, 1)
    html = built.html.read_text(encoding="utf-8")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "not a task score" in html
    assert "| Model |" in built.markdown.read_text(encoding="utf-8")


def test_build_report_lists_every_bad_file(tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    results_dir.mkdir()
    (results_dir / "a.json").write_text("{}", encoding="utf-8")
    (results_dir / "b.json").write_text("not json", encoding="utf-8")
    with pytest.raises(IntegrityError) as raised:
        build_report(results_dir, tmp_path / "site")
    assert "a.json" in str(raised.value)
    assert "b.json" in str(raised.value)


def test_empty_results_directory_gives_an_empty_table(tmp_path: Path) -> None:
    (tmp_path / "results").mkdir()
    built = build_report(tmp_path / "results", tmp_path / "site")
    assert "No results yet." in built.markdown.read_text(encoding="utf-8")


def test_summary_lists_groups_and_overall(tmp_path: Path) -> None:
    text = format_summary(make_result(tmp_path))
    lines = text.splitlines()
    assert lines[0].split()[:3] == ["Group", "Positions", "Mean"]
    assert any(line.startswith("overall") for line in lines)
    assert "k=20  run: valid" in text
