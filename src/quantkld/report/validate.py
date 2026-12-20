import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from quantkld.checksums import is_sha256_hex
from quantkld.errors import IntegrityError
from quantkld.jsonfields import FieldReader
from quantkld.report.result import (
    QUANT_FORMATS,
    RESULT_KIND,
    STATUSES,
    result_file_name,
)

MAX_RESULT_BYTES = 1024 * 1024
SUPPORTED_RESULT_MAJOR = 0
LOCAL_PATH = re.compile(r"^(/|~|[A-Za-z]:[\\/])|\\")


@dataclass(frozen=True)
class ResultRecord:
    model_id: str
    model_revision: str
    precision: str
    quant_format: str
    quant_source: str
    quant_id: str
    server_name: str
    server_version: str
    mode: str
    k: int
    prompt_set: str
    fingerprint_id: str
    manifest_sha256: str
    measured: str
    status: str
    valid: bool
    partial: bool
    submitter: str
    mean_kld: float
    ci_low: float
    ci_high: float
    kld_p99: float
    top1_agreement: float
    ppl_ratio: float | None
    coverage: float
    inside_noise_floor: bool | None
    noise_floor_measured: bool
    retraction_reason: str | None


def leaked_strings(value: Any, path: str = "result") -> list[str]:
    if isinstance(value, str):
        if "://" in value or LOCAL_PATH.search(value):
            return [f"{path} looks like a URL or a local path"]
        return []
    if isinstance(value, dict):
        return [
            problem
            for key, item in value.items()
            for problem in leaked_strings(item, f"{path}.{key}")
        ]
    if isinstance(value, list):
        return [
            problem
            for index, item in enumerate(value)
            for problem in leaked_strings(item, f"{path}[{index}]")
        ]
    return []


def share(fields: FieldReader, key: str) -> float:
    value = fields.number(key)
    if not 0.0 <= value <= 1.0:
        raise fields.fail(key, "must be between 0 and 1")
    return value


def check_result_format(text: object) -> None:
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]+\.[0-9]+", text):
        raise IntegrityError("result: result_format must be MAJOR.MINOR")
    if int(text.split(".")[0]) != SUPPORTED_RESULT_MAJOR:
        raise IntegrityError(f"result: result_format {text} is not supported")


def parse_interval(fields: FieldReader, key: str) -> tuple[float, float]:
    value = fields.raw(key)
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(item, int | float) and not isinstance(item, bool) for item in value)
        or value[0] > value[1]
    ):
        raise fields.fail(key, "must be an ordered pair of numbers")
    return float(value[0]), float(value[1])


def check_metrics(fields: FieldReader) -> None:
    groups = fields.child("groups")
    for summary in [fields.child("overall"), *(groups.child(name) for name in groups.data)]:
        if summary.integer("positions") < 1 or summary.integer("prompts") < 1:
            raise summary.fail("positions", "must be at least 1")
        parse_interval(summary, "mean_kld_ci95")
        summary.number("mean_kld")
        summary.number("kld_p99")
        share(summary, "top1_agreement")
        share(summary, "coverage")
        share(summary, "floored_share")
        summary.optional_number("ppl_ratio")


def parse_result(data: Any) -> ResultRecord:
    fields = FieldReader(data, "result", IntegrityError)
    if fields.string("kind") != RESULT_KIND:
        raise fields.fail("kind", f"must be '{RESULT_KIND}'")
    check_result_format(fields.raw("result_format"))
    leaks = leaked_strings(data)
    if leaks:
        raise IntegrityError("; ".join(leaks))
    measured = fields.string("measured")
    try:
        date.fromisoformat(measured)
    except ValueError as error:
        raise fields.fail("measured", "must be an ISO date") from error
    status = fields.string("status")
    if status not in STATUSES:
        raise fields.fail("status", f"must be one of {', '.join(STATUSES)}")
    retraction_reason = fields.optional_string("retraction_reason")
    if status == "retracted" and retraction_reason is None:
        raise fields.fail("retraction_reason", "is required for a retracted result")
    model = fields.child("model")
    quant = fields.child("quant")
    server = fields.child("server")
    fingerprint = fields.child("fingerprint")
    prompt_set = fields.child("prompt_set")
    quant_format = quant.string("format")
    if quant_format not in QUANT_FORMATS:
        raise quant.fail("format", f"must be one of {', '.join(QUANT_FORMATS)}")
    quant.string_map("settings")
    server.string_map("settings")
    manifest_sha256 = fingerprint.string("manifest_sha256")
    if not is_sha256_hex(manifest_sha256) or not is_sha256_hex(prompt_set.string("sha256")):
        raise fingerprint.fail(
            "manifest_sha256", "and the prompt-set sha256 must be SHA-256 digests"
        )
    k = fields.integer("k")
    if not 1 <= k <= fingerprint.integer("k_ref"):
        raise fields.fail("k", "must be between 1 and the fingerprint's k_ref")
    if server.string("mode") not in {"prompt", "per_position"}:
        raise server.fail("mode", "must be prompt or per_position")
    metrics = fields.child("metrics")
    check_metrics(metrics)
    overall = metrics.child("overall")
    ci_low, ci_high = parse_interval(overall, "mean_kld_ci95")
    inside = fields.raw("inside_noise_floor")
    if inside is not None and not isinstance(inside, bool):
        raise fields.fail("inside_noise_floor", "must be true, false or null")
    problems = fields.raw("problems")
    if not isinstance(problems, list) or not all(isinstance(item, str) for item in problems):
        raise fields.fail("problems", "must be a list of strings")
    valid = fields.boolean("valid")
    if valid == bool(problems):
        raise fields.fail("valid", "must be true exactly when there are no problems")
    fields.string_map("checks")
    return ResultRecord(
        model_id=model.string("id"),
        model_revision=model.string("revision"),
        precision=model.string("precision"),
        quant_format=quant_format,
        quant_source=quant.string("source"),
        quant_id=quant.string("id"),
        server_name=server.string("name"),
        server_version=server.string("version"),
        mode=server.string("mode"),
        k=k,
        prompt_set=f"{prompt_set.string('name')}-{prompt_set.integer('version')}",
        fingerprint_id=fingerprint.string("id"),
        manifest_sha256=manifest_sha256,
        measured=measured,
        status=status,
        valid=valid,
        partial=fields.boolean("partial"),
        submitter=fields.string("submitter"),
        mean_kld=overall.number("mean_kld"),
        ci_low=ci_low,
        ci_high=ci_high,
        kld_p99=overall.number("kld_p99"),
        top1_agreement=overall.number("top1_agreement"),
        ppl_ratio=overall.optional_number("ppl_ratio"),
        coverage=overall.number("coverage"),
        inside_noise_floor=inside,
        noise_floor_measured=fingerprint.has("noise_floor"),
        retraction_reason=retraction_reason,
    )


def submission_problems(record: ResultRecord) -> list[str]:
    problems: list[str] = []
    if not record.valid:
        problems.append("the run is marked invalid")
    if record.partial:
        problems.append("partial runs cannot be submitted")
    return problems


def load_result_file(path: Path) -> tuple[dict[str, Any], ResultRecord]:
    if path.stat().st_size > MAX_RESULT_BYTES:
        raise IntegrityError(f"{path.name} is larger than {MAX_RESULT_BYTES} bytes")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise IntegrityError(f"{path.name} is not valid UTF-8 JSON: {error}") from error
    record = parse_result(data)
    expected = result_file_name(data)
    if path.name != expected:
        raise IntegrityError(f"{path.name} should be named {expected}")
    return data, record
