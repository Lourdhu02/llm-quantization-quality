import json
from collections.abc import Sequence
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from quantkld.checksums import sha256_bytes, sha256_file
from quantkld.errors import UsageError
from quantkld.fingerprint.model import (
    MANIFEST_DIGEST_NAME,
    MANIFEST_NAME,
    PROMPTS_FILE_NAME,
    FileEntry,
    Manifest,
)
from quantkld.fingerprint.parquet_schema import prompts_schema, topk_schema
from quantkld.fingerprint.records import PromptRecord, ScoredPosition, check_records

DEFAULT_ROWS_PER_FILE = 50_000
COMPRESSION = "zstd"


def prepare_output_directory(directory: Path) -> None:
    if directory.exists() and (not directory.is_dir() or any(directory.iterdir())):
        raise UsageError(f"output directory {directory} must not exist or must be empty")
    directory.mkdir(parents=True, exist_ok=True)


def write_prompts_file(path: Path, records: Sequence[PromptRecord]) -> None:
    table = pa.table(
        {
            "prompt_id": [record.prompt_id for record in records],
            "group": [record.group for record in records],
            "token_ids": [list(record.token_ids) for record in records],
            "score_mask": [list(record.score_mask) for record in records],
        },
        schema=prompts_schema(),
    )
    pq.write_table(table, path, compression=COMPRESSION)


def write_topk_file(path: Path, rows: Sequence[tuple[str, ScoredPosition]], k_ref: int) -> None:
    table = pa.table(
        {
            "prompt_id": [prompt_id for prompt_id, _ in rows],
            "position": [scored.position for _, scored in rows],
            "actual_id": [scored.actual_id for _, scored in rows],
            "actual_logprob": [scored.actual_logprob for _, scored in rows],
            "top_ids": [list(scored.top_ids) for _, scored in rows],
            "top_logprobs": [list(scored.top_logprobs) for _, scored in rows],
        },
        schema=topk_schema(k_ref),
    )
    pq.write_table(table, path, compression=COMPRESSION)


def file_entry(directory: Path, name: str) -> FileEntry:
    path = directory / name
    return FileEntry(path=name, sha256=sha256_file(path), bytes=path.stat().st_size)


def write_manifest(directory: Path, manifest: Manifest) -> str:
    text = json.dumps(manifest.to_json(), indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    data = text.encode("utf-8")
    (directory / MANIFEST_NAME).write_bytes(data)
    digest = sha256_bytes(data)
    (directory / MANIFEST_DIGEST_NAME).write_bytes(f"{digest}  {MANIFEST_NAME}\n".encode())
    return digest


def write_fingerprint(
    directory: Path,
    manifest: Manifest,
    records: Sequence[PromptRecord],
    rows_per_file: int = DEFAULT_ROWS_PER_FILE,
) -> tuple[Manifest, str]:
    if rows_per_file < 1:
        raise UsageError("rows per file must be at least 1")
    scored_positions = check_records(records, manifest.k_ref)
    if manifest.prompt_count != len(records) or manifest.scored_positions != scored_positions:
        raise UsageError("manifest counts do not match the records")
    prepare_output_directory(directory)
    write_prompts_file(directory / PROMPTS_FILE_NAME, records)
    names = [PROMPTS_FILE_NAME]
    rows = [(record.prompt_id, scored) for record in records for scored in record.positions]
    for shard, start in enumerate(range(0, max(len(rows), 1), rows_per_file)):
        name = f"topk-{shard:05d}.parquet"
        write_topk_file(directory / name, rows[start : start + rows_per_file], manifest.k_ref)
        names.append(name)
    final = manifest.with_files(tuple(file_entry(directory, name) for name in names))
    return final, write_manifest(directory, final)
