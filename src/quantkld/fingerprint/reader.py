import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from quantkld.checksums import is_sha256_hex, sha256_bytes, sha256_file
from quantkld.errors import IntegrityError
from quantkld.fingerprint.model import (
    MANIFEST_DIGEST_NAME,
    MANIFEST_NAME,
    PROMPTS_FILE_NAME,
    TOPK_FILE_PATTERN,
    FileEntry,
    Manifest,
    manifest_from_json,
)
from quantkld.fingerprint.parquet_schema import check_schema, prompts_schema, topk_schema
from quantkld.fingerprint.records import PromptRecord, ScoredPosition, check_records

MIN_PYARROW_VERSION = (14, 0, 1)
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
DEFAULT_MAX_FILE_BYTES = 200 * 1024 * 1024


@dataclass(frozen=True)
class Fingerprint:
    manifest: Manifest
    manifest_sha256: str
    records: tuple[PromptRecord, ...]

    @property
    def fingerprint_id(self) -> str:
        return self.manifest.fingerprint_id


def pyarrow_version_tuple(text: str) -> tuple[int, ...]:
    numbers: list[int] = []
    for part in text.split(".")[:3]:
        digits = "".join(character for character in part if character.isdigit())
        numbers.append(int(digits) if digits else 0)
    return tuple(numbers)


def check_pyarrow_version(text: str = pa.__version__) -> None:
    if pyarrow_version_tuple(text) < MIN_PYARROW_VERSION:
        raise IntegrityError(
            f"PyArrow {text} is too old to read fingerprints safely; 14.0.1 or later is required"
        )


def reject_constant(name: str) -> Any:
    raise IntegrityError(f"manifest.json contains the non-standard number {name}")


def read_manifest_bytes(directory: Path) -> bytes:
    path = directory / MANIFEST_NAME
    if not path.is_file():
        raise IntegrityError(f"{MANIFEST_NAME} not found in the fingerprint directory")
    if path.stat().st_size > MAX_MANIFEST_BYTES:
        raise IntegrityError(f"{MANIFEST_NAME} is larger than {MAX_MANIFEST_BYTES} bytes")
    return path.read_bytes()


def read_sidecar_digest(directory: Path) -> str | None:
    path = directory / MANIFEST_DIGEST_NAME
    if not path.is_file():
        return None
    if path.stat().st_size > 1024:
        raise IntegrityError(f"{MANIFEST_DIGEST_NAME} is too large")
    fields = path.read_text(encoding="utf-8").split()
    if not fields or not is_sha256_hex(fields[0]):
        raise IntegrityError(f"{MANIFEST_DIGEST_NAME} does not hold a SHA-256 digest")
    return fields[0]


def load_manifest(directory: Path, expected_sha256: str | None = None) -> tuple[Manifest, str]:
    data = read_manifest_bytes(directory)
    digest = sha256_bytes(data)
    for label, expected in (
        ("the published", expected_sha256),
        (MANIFEST_DIGEST_NAME, read_sidecar_digest(directory)),
    ):
        if expected is not None and expected.lower() != digest:
            raise IntegrityError(f"{MANIFEST_NAME} SHA-256 does not match {label} digest")
    try:
        parsed = json.loads(data.decode("utf-8"), parse_constant=reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise IntegrityError(f"{MANIFEST_NAME} is not valid UTF-8 JSON: {error}") from error
    return manifest_from_json(parsed), digest


def check_file_list(manifest: Manifest) -> tuple[FileEntry, list[FileEntry]]:
    names = [entry.path for entry in manifest.files]
    if len(set(names)) != len(names):
        raise IntegrityError("manifest lists a file twice")
    prompts_entries = [entry for entry in manifest.files if entry.path == PROMPTS_FILE_NAME]
    topk_entries = [entry for entry in manifest.files if TOPK_FILE_PATTERN.fullmatch(entry.path)]
    unknown = sorted(set(names) - {PROMPTS_FILE_NAME} - {entry.path for entry in topk_entries})
    if unknown:
        raise IntegrityError(f"manifest lists unexpected files: {unknown}")
    if len(prompts_entries) != 1 or not topk_entries:
        raise IntegrityError("manifest must list prompts.parquet and at least one topk file")
    return prompts_entries[0], sorted(topk_entries, key=lambda entry: entry.path)


def verify_file(directory: Path, entry: FileEntry, max_file_bytes: int) -> Path:
    path = directory / entry.path
    if entry.bytes < 0 or entry.bytes > max_file_bytes:
        raise IntegrityError(
            f"{entry.path}: declared size {entry.bytes} exceeds the limit of {max_file_bytes} bytes"
        )
    if not path.is_file():
        raise IntegrityError(f"{entry.path} listed in the manifest is missing")
    if path.stat().st_size != entry.bytes:
        raise IntegrityError(f"{entry.path}: size does not match the manifest")
    if sha256_file(path) != entry.sha256:
        raise IntegrityError(f"{entry.path}: SHA-256 does not match the manifest")
    return path


def read_checked_table(path: Path, expected_schema: Any) -> Any:
    try:
        parquet_file = pq.ParquetFile(path)
        check_schema(parquet_file.schema_arrow, expected_schema, path.name)
        return parquet_file.read(columns=[field.name for field in expected_schema])
    except IntegrityError:
        raise
    except (OSError, ValueError, pa.ArrowException) as error:
        raise IntegrityError(f"{path.name}: cannot be read as Parquet: {error}") from error


def column(table: Any, name: str) -> list[Any]:
    values = table.column(name).to_pylist()
    if any(value is None for value in values):
        raise IntegrityError(f"column {name} contains null values")
    return list(values)


def read_positions(
    paths: Sequence[Path], k_ref: int
) -> tuple[dict[str, list[ScoredPosition]], list[str]]:
    by_prompt: dict[str, list[ScoredPosition]] = {}
    order: list[str] = []
    for path in paths:
        table = read_checked_table(path, topk_schema(k_ref))
        rows = zip(
            column(table, "prompt_id"),
            column(table, "position"),
            column(table, "actual_id"),
            column(table, "actual_logprob"),
            column(table, "top_ids"),
            column(table, "top_logprobs"),
            strict=True,
        )
        for prompt_id, position, actual_id, actual_logprob, top_ids, top_logprobs in rows:
            if not order or order[-1] != prompt_id:
                if prompt_id in by_prompt:
                    raise IntegrityError(f"topk rows for prompt {prompt_id} are not contiguous")
                order.append(prompt_id)
                by_prompt[prompt_id] = []
            by_prompt[prompt_id].append(
                ScoredPosition(
                    position=position,
                    actual_id=actual_id,
                    actual_logprob=actual_logprob,
                    top_ids=tuple(top_ids),
                    top_logprobs=tuple(top_logprobs),
                )
            )
    return by_prompt, order


def read_records(
    prompts_path: Path, topk_paths: Sequence[Path], k_ref: int
) -> tuple[PromptRecord, ...]:
    table = read_checked_table(prompts_path, prompts_schema())
    by_prompt, order = read_positions(topk_paths, k_ref)
    prompt_ids = column(table, "prompt_id")
    scored_ids = [prompt_id for prompt_id in prompt_ids if prompt_id in by_prompt]
    if scored_ids != order or set(by_prompt) - set(prompt_ids):
        raise IntegrityError("topk rows do not follow the prompt order in prompts.parquet")
    return tuple(
        PromptRecord(
            prompt_id=prompt_id,
            group=group,
            token_ids=tuple(token_ids),
            score_mask=tuple(score_mask),
            positions=tuple(by_prompt.get(prompt_id, [])),
        )
        for prompt_id, group, token_ids, score_mask in zip(
            prompt_ids,
            column(table, "group"),
            column(table, "token_ids"),
            column(table, "score_mask"),
            strict=True,
        )
    )


def check_row_counts(prompts_path: Path, topk_paths: Sequence[Path], manifest: Manifest) -> None:
    try:
        prompt_rows = pq.ParquetFile(prompts_path).metadata.num_rows
        position_rows = sum(pq.ParquetFile(path).metadata.num_rows for path in topk_paths)
    except (OSError, ValueError, pa.ArrowException) as error:
        raise IntegrityError(f"cannot read Parquet metadata: {error}") from error
    if prompt_rows != manifest.prompt_count or position_rows != manifest.scored_positions:
        raise IntegrityError("Parquet row counts do not match the manifest counts")


def read_fingerprint(
    directory: Path,
    expected_manifest_sha256: str | None = None,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> Fingerprint:
    check_pyarrow_version()
    manifest, digest = load_manifest(directory, expected_manifest_sha256)
    prompts_entry, topk_entries = check_file_list(manifest)
    prompts_path = verify_file(directory, prompts_entry, max_file_bytes)
    topk_paths = [verify_file(directory, entry, max_file_bytes) for entry in topk_entries]
    check_row_counts(prompts_path, topk_paths, manifest)
    records = read_records(prompts_path, topk_paths, manifest.k_ref)
    if check_records(records, manifest.k_ref) != manifest.scored_positions:
        raise IntegrityError("scored positions do not match the manifest counts")
    return Fingerprint(manifest=manifest, manifest_sha256=digest, records=records)
