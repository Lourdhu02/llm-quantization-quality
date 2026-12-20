import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from quantkld.checksums import sha256_file
from quantkld.errors import IntegrityError, UsageError
from quantkld.fingerprint import PromptRecord, write_fingerprint
from tests.synthetic import make_manifest, make_reference


def test_writes_manifest_files_and_digest(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=3, length=8)
    manifest = make_manifest(reference.records)
    directory = tmp_path / "fp"
    final, digest = write_fingerprint(directory, manifest, reference.records, rows_per_file=10)
    names = sorted(path.name for path in directory.iterdir())
    assert names == [
        "manifest.json",
        "manifest.json.sha256",
        "prompts.parquet",
        "topk-00000.parquet",
        "topk-00001.parquet",
    ]
    assert sha256_file(directory / "manifest.json") == digest
    sidecar = (directory / "manifest.json.sha256").read_text(encoding="utf-8")
    assert sidecar == f"{digest}  manifest.json\n"
    data = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    assert data["format_version"] == "0.1"
    assert data["counts"] == {"prompts": 3, "scored_positions": 18}
    for entry in final.files:
        assert entry.sha256 == sha256_file(directory / entry.path)
        assert entry.bytes == (directory / entry.path).stat().st_size


def test_parquet_columns_use_compact_types(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=1, length=5)
    write_fingerprint(tmp_path / "fp", make_manifest(reference.records), reference.records)
    schema = pq.read_schema(tmp_path / "fp" / "topk-00000.parquet")
    top_ids = schema.field("top_ids").type
    top_logprobs = schema.field("top_logprobs").type
    assert pa.types.is_fixed_size_list(top_ids)
    assert top_ids.list_size == 64
    assert top_ids.value_type == pa.int32()
    assert top_logprobs.value_type == pa.float32()
    assert schema.field("actual_logprob").type == pa.float32()


def test_manifest_has_no_paths_or_urls(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=1, length=5)
    directory = tmp_path / "secret-location"
    write_fingerprint(directory, make_manifest(reference.records), reference.records)
    text = (directory / "manifest.json").read_text(encoding="utf-8")
    assert "secret-location" not in text
    assert "http" not in text


def test_refuses_non_empty_directory(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=1, length=5)
    (tmp_path / "fp").mkdir()
    (tmp_path / "fp" / "other.txt").write_text("x", encoding="utf-8")
    with pytest.raises(UsageError, match="must not exist or must be empty"):
        write_fingerprint(tmp_path / "fp", make_manifest(reference.records), reference.records)


def test_refuses_inconsistent_records(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=1, length=5)
    record = reference.records[0]
    broken = PromptRecord(
        prompt_id=record.prompt_id,
        group=record.group,
        token_ids=record.token_ids,
        score_mask=(True, *record.score_mask[1:]),
        positions=record.positions,
    )
    with pytest.raises(IntegrityError, match="position 0"):
        write_fingerprint(tmp_path / "fp", make_manifest([broken]), [broken])


def test_refuses_wrong_counts(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=2, length=5)
    manifest = make_manifest(reference.records[:1])
    with pytest.raises(UsageError, match="counts"):
        write_fingerprint(tmp_path / "fp", manifest, reference.records)
