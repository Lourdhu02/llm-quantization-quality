import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from quantkld import __version__
from quantkld.compare.scoring import Comparison
from quantkld.compare.validity import inside_noise_floor
from quantkld.fingerprint.model import noise_floor_to_json
from quantkld.fingerprint.reader import Fingerprint
from quantkld.jsonfields import JsonObject

RESULT_KIND = "quantkld-result"
RESULT_FORMAT = "0.1"
QUANT_FORMATS = ("FP8", "NVFP4", "AWQ", "GPTQ", "AutoRound", "GGUF")
STATUSES = ("reference", "reproduced", "submitted", "retracted")
SLUG_INVALID = re.compile(r"[^a-z0-9.]+")


@dataclass(frozen=True)
class RunMetadata:
    measured: str
    quant_format: str | None = None
    quant_source: str | None = None
    quant_id: str | None = None
    quant_settings: dict[str, str] = field(default_factory=dict)
    server_settings: dict[str, str] = field(default_factory=dict)
    server_version: str | None = None
    hardware: str | None = None
    submitter: str | None = None
    partial: bool = False


def missing_metadata(metadata: RunMetadata) -> list[str]:
    required = {
        "quant format": metadata.quant_format,
        "quant source": metadata.quant_source,
        "server version": metadata.server_version,
        "hardware": metadata.hardware,
        "submitter": metadata.submitter,
    }
    return [name for name, value in required.items() if not value]


def slug(text: str | None) -> str:
    if not text:
        return "unknown"
    cleaned = SLUG_INVALID.sub("-", text.lower()).strip("-.")
    return cleaned or "unknown"


def build_result(
    fingerprint: Fingerprint,
    comparison: Comparison,
    server_name: str,
    mode: str,
    metadata: RunMetadata,
    problems: list[str],
    checks: dict[str, str],
) -> JsonObject:
    manifest = fingerprint.manifest
    return {
        "kind": RESULT_KIND,
        "result_format": RESULT_FORMAT,
        "tool_version": __version__,
        "measured": metadata.measured,
        "status": "submitted",
        "partial": metadata.partial,
        "valid": not problems,
        "problems": list(problems),
        "submitter": metadata.submitter,
        "model": {
            "id": manifest.model.id,
            "revision": manifest.model.revision,
            "precision": manifest.model.precision,
            "licence": manifest.model.licence,
        },
        "quant": {
            "format": metadata.quant_format,
            "source": metadata.quant_source,
            "id": slug(metadata.quant_id or quant_id_from_source(metadata.quant_source)),
            "settings": dict(sorted(metadata.quant_settings.items())),
        },
        "server": {
            "name": server_name,
            "version": metadata.server_version,
            "mode": mode,
            "settings": dict(sorted(metadata.server_settings.items())),
        },
        "hardware": metadata.hardware,
        "fingerprint": {
            "id": manifest.fingerprint_id,
            "manifest_sha256": fingerprint.manifest_sha256,
            "format_version": manifest.format_version,
            "k_ref": manifest.k_ref,
            "noise_floor": noise_floor_to_json(manifest.noise_floor),
        },
        "prompt_set": {
            "name": manifest.prompt_set.name,
            "version": manifest.prompt_set.version,
            "sha256": manifest.prompt_set.sha256,
        },
        "k": comparison.k,
        "checks": dict(sorted(checks.items())),
        "metrics": comparison.metrics_json(),
        "inside_noise_floor": inside_noise_floor(comparison, manifest.noise_floor),
    }


def quant_id_from_source(source: str | None) -> str | None:
    if not source:
        return None
    return source.rstrip("/").split("/")[-1].split("@")[0]


def result_file_name(result: JsonObject) -> str:
    parts = [
        slug(str(result["model"]["id"]).split("/")[-1]),
        slug(result["quant"]["format"]),
        slug(result["quant"]["id"]),
        slug(result["server"]["name"]),
        slug(result["measured"]),
    ]
    return "__".join(parts) + ".json"


def result_json_text(result: JsonObject) -> str:
    return json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def write_result(result: JsonObject, out: Path) -> Path:
    path = out if out.suffix == ".json" and not out.is_dir() else out / result_file_name(result)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(result_json_text(result).encode("utf-8"))
    return path
