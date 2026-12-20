import json
import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from quantkld.checksums import sha256_bytes, sha256_file
from quantkld.errors import IntegrityError
from quantkld.fingerprint import read_fingerprint, write_fingerprint
from quantkld.fingerprint.reader import check_pyarrow_version
from tests.synthetic import make_manifest, make_reference


def build(tmp_path: Path, rows_per_file: int = 50_000) -> tuple[Path, str]:
    reference = make_reference(prompt_count=3, length=8)
    directory = tmp_path / "fp"
    _, digest = write_fingerprint(
        directory, make_manifest(reference.records), reference.records, rows_per_file
    )
    return directory, digest


def rewrite_manifest(directory: Path, change: Callable[[dict[str, Any]], None]) -> str:
    data = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    change(data)
    raw = json.dumps(data, indent=2).encode()
    (directory / "manifest.json").write_bytes(raw)
    digest = sha256_bytes(raw)
    (directory / "manifest.json.sha256").write_text(f"{digest}  manifest.json\n", encoding="utf-8")
    return digest


def replace_data_file(directory: Path, name: str, table: Any) -> None:
    pq.write_table(table, directory / name)

    def update(data: dict[str, Any]) -> None:
        for entry in data["files"]:
            if entry["path"] == name:
                entry["sha256"] = sha256_file(directory / name)
                entry["bytes"] = (directory / name).stat().st_size

    rewrite_manifest(directory, update)


def test_round_trip_keeps_records(tmp_path: Path) -> None:
    reference = make_reference(prompt_count=3, length=8)
    directory = tmp_path / "fp"
    manifest, digest = write_fingerprint(
        directory, make_manifest(reference.records), reference.records, rows_per_file=7
    )
    fingerprint = read_fingerprint(directory, expected_manifest_sha256=digest)
    assert fingerprint.manifest == manifest
    assert fingerprint.manifest_sha256 == digest
    assert fingerprint.fingerprint_id == "synthetic@example-1"
    for read, written in zip(fingerprint.records, reference.records, strict=True):
        assert read.prompt_id == written.prompt_id
        assert read.token_ids == written.token_ids
        assert read.score_mask == written.score_mask
        for read_position, written_position in zip(read.positions, written.positions, strict=True):
            assert read_position.top_ids == written_position.top_ids
            assert read_position.top_logprobs == pytest.approx(
                written_position.top_logprobs, rel=1e-6, abs=1e-6
            )


def test_rejects_changed_data_file(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    target = directory / "topk-00000.parquet"
    data = bytearray(target.read_bytes())
    data[len(data) // 2] ^= 0xFF
    target.write_bytes(bytes(data))
    with pytest.raises(IntegrityError, match="SHA-256 does not match the manifest"):
        read_fingerprint(directory)


def test_rejects_truncated_file(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    target = directory / "prompts.parquet"
    target.write_bytes(target.read_bytes()[:-10])
    with pytest.raises(IntegrityError, match="size does not match"):
        read_fingerprint(directory)


def test_rejects_wrong_published_digest(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    with pytest.raises(IntegrityError, match="the published digest"):
        read_fingerprint(directory, expected_manifest_sha256="0" * 64)


def test_rejects_changed_manifest_without_sidecar_update(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    path = directory / "manifest.json"
    path.write_text(path.read_text(encoding="utf-8").replace("BF16", "FP8"), encoding="utf-8")
    with pytest.raises(IntegrityError, match=r"manifest\.json\.sha256"):
        read_fingerprint(directory)


def test_rejects_files_over_the_size_limit(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    with pytest.raises(IntegrityError, match="exceeds the limit"):
        read_fingerprint(directory, max_file_bytes=100)


@pytest.mark.parametrize("version", ["1.0", "2.3", "0", "zero", 1])
def test_rejects_unsupported_format_versions(tmp_path: Path, version: object) -> None:
    directory, _ = build(tmp_path)

    def change(data: dict[str, Any]) -> None:
        data["format_version"] = version

    rewrite_manifest(directory, change)
    with pytest.raises(IntegrityError, match=r"format_version|not supported"):
        read_fingerprint(directory)


def test_accepts_newer_minor_version_with_unknown_fields(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)

    def change(data: dict[str, Any]) -> None:
        data["format_version"] = "0.7"
        data["future_field"] = {"anything": [1, 2]}

    digest = rewrite_manifest(directory, change)
    assert read_fingerprint(directory).manifest_sha256 == digest


def test_rejects_listed_paths_outside_the_layout(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)

    def change(data: dict[str, Any]) -> None:
        data["files"].append({"path": "../escape.parquet", "sha256": "0" * 64, "bytes": 1})

    rewrite_manifest(directory, change)
    with pytest.raises(IntegrityError, match="unexpected files"):
        read_fingerprint(directory)


def test_rejects_non_standard_numbers(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    (directory / "manifest.json.sha256").unlink()
    path = directory / "manifest.json"
    path.write_text(
        path.read_text(encoding="utf-8").replace('"k_ref": 64', '"k_ref": NaN'), encoding="utf-8"
    )
    with pytest.raises(IntegrityError, match="non-standard number"):
        read_fingerprint(directory)


def test_rejects_pickle_in_place_of_parquet(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    payload = pickle.dumps({"token_ids": [1, 2, 3]})
    (directory / "prompts.parquet").write_bytes(payload)

    def update(data: dict[str, Any]) -> None:
        for entry in data["files"]:
            if entry["path"] == "prompts.parquet":
                entry["sha256"] = sha256_bytes(payload)
                entry["bytes"] = len(payload)

    rewrite_manifest(directory, update)
    with pytest.raises(IntegrityError, match="Parquet"):
        read_fingerprint(directory)


def test_rejects_extension_type_columns(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    original = pq.read_table(directory / "prompts.parquet")
    marked = pa.field(
        "token_ids", pa.list_(pa.int32()), metadata={b"ARROW:extension:name": b"unknown.type"}
    )
    schema = original.schema.set(original.schema.get_field_index("token_ids"), marked)
    replace_data_file(directory, "prompts.parquet", original.cast(schema))
    with pytest.raises(IntegrityError, match="extension type"):
        read_fingerprint(directory)


def test_rejects_unexpected_column_types(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    original = pq.read_table(directory / "prompts.parquet")
    widened = original.cast(
        original.schema.set(
            original.schema.get_field_index("token_ids"),
            pa.field("token_ids", pa.list_(pa.int64())),
        )
    )
    replace_data_file(directory, "prompts.parquet", widened)
    with pytest.raises(IntegrityError, match="has type"):
        read_fingerprint(directory)


def test_rejects_reordered_prompts(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)
    original = pq.read_table(directory / "prompts.parquet")
    replace_data_file(directory, "prompts.parquet", original.take([1, 0, 2]))
    with pytest.raises(IntegrityError, match="prompt order"):
        read_fingerprint(directory)


def test_rejects_count_mismatch(tmp_path: Path) -> None:
    directory, _ = build(tmp_path)

    def change(data: dict[str, Any]) -> None:
        data["counts"]["scored_positions"] += 1

    rewrite_manifest(directory, change)
    with pytest.raises(IntegrityError, match="row counts"):
        read_fingerprint(directory)


def test_rejects_old_pyarrow() -> None:
    with pytest.raises(IntegrityError, match=r"14\.0\.1"):
        check_pyarrow_version("14.0.0")
    check_pyarrow_version("14.0.1")
    check_pyarrow_version("21.0.0")
