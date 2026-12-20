import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from quantkld.errors import IntegrityError, QuantkldError, UsageError
from quantkld.fingerprint import (
    cached_fingerprint_path,
    check_fingerprint_id,
    fetch_fingerprint,
    find_entry,
    load_index,
    read_fingerprint,
    write_fingerprint,
)
from quantkld.fingerprint.index import parse_index
from tests.synthetic import make_manifest, make_reference

REPOSITORY_INDEX = Path(__file__).resolve().parents[2] / "fingerprints" / "index.json"
HOST = "https://files.example.invalid/synthetic/"


class FileHost:
    def __init__(self, directory: Path) -> None:
        self.files = {path.name: path.read_bytes() for path in directory.iterdir()}
        self.requests: list[str] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request.url.path)
        name = request.url.path.rsplit("/", 1)[-1]
        if name not in self.files:
            return httpx.Response(404)
        return httpx.Response(200, content=self.files[name])

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handler))


def publish(tmp_path: Path) -> tuple[FileHost, dict[str, Any]]:
    reference = make_reference(prompt_count=3, length=8)
    _, digest = write_fingerprint(
        tmp_path / "published", make_manifest(reference.records), reference.records
    )
    entry = {
        "id": "synthetic@example-1",
        "model_id": "example/synthetic",
        "model_revision": "0" * 40,
        "precision": "BF16",
        "licence": "Apache-2.0",
        "prompt_set": "example-1",
        "k_ref": 64,
        "url": HOST,
        "manifest_sha256": digest,
        "status": "current",
        "noise_floor": None,
    }
    return FileHost(tmp_path / "published"), {"index_format": 1, "fingerprints": [entry]}


def write_index(tmp_path: Path, index: dict[str, Any]) -> str:
    path = tmp_path / "index.json"
    path.write_text(json.dumps(index), encoding="utf-8")
    return str(path)


def test_repository_index_is_valid() -> None:
    with httpx.Client() as client:
        assert load_index(str(REPOSITORY_INDEX), client) == []


def test_fetch_downloads_and_verifies(tmp_path: Path) -> None:
    host, index = publish(tmp_path)
    with host.client() as client:
        entry = find_entry(load_index(write_index(tmp_path, index), client), "synthetic@example-1")
        path = fetch_fingerprint(entry, tmp_path / "cache", client)
    assert path == cached_fingerprint_path(tmp_path / "cache", "synthetic@example-1")
    assert read_fingerprint(path).manifest_sha256 == entry.manifest_sha256
    downloaded = len(host.requests)
    with host.client() as client:
        assert fetch_fingerprint(entry, tmp_path / "cache", client) == path
    assert len(host.requests) == downloaded


def test_index_can_be_read_over_http(tmp_path: Path) -> None:
    host, index = publish(tmp_path)
    host.files["index.json"] = json.dumps(index).encode()
    with host.client() as client:
        entries = load_index(HOST + "index.json", client)
    assert entries[0].k_ref == 64


def test_tampered_download_is_refused_and_cleaned_up(tmp_path: Path) -> None:
    host, index = publish(tmp_path)
    data = bytearray(host.files["topk-00000.parquet"])
    data[100] ^= 0xFF
    host.files["topk-00000.parquet"] = bytes(data)
    with host.client() as client:
        entry = load_index(write_index(tmp_path, index), client)[0]
        with pytest.raises(IntegrityError, match="does not match the manifest"):
            fetch_fingerprint(entry, tmp_path / "cache", client)
    assert not (tmp_path / "cache" / "fingerprints").exists() or not any(
        (tmp_path / "cache" / "fingerprints").iterdir()
    )


def test_manifest_digest_must_match_the_index(tmp_path: Path) -> None:
    host, index = publish(tmp_path)
    index["fingerprints"][0]["manifest_sha256"] = "f" * 64
    with host.client() as client:
        entry = load_index(write_index(tmp_path, index), client)[0]
        with pytest.raises(IntegrityError, match="index SHA-256"):
            fetch_fingerprint(entry, tmp_path / "cache", client)


def test_oversized_files_are_refused(tmp_path: Path) -> None:
    host, index = publish(tmp_path)
    with host.client() as client:
        entry = load_index(write_index(tmp_path, index), client)[0]
        with pytest.raises(IntegrityError, match="size limit"):
            fetch_fingerprint(entry, tmp_path / "cache", client, max_file_bytes=10)


def test_missing_file_is_a_fetch_error(tmp_path: Path) -> None:
    host, index = publish(tmp_path)
    del host.files["prompts.parquet"]
    with host.client() as client:
        entry = load_index(write_index(tmp_path, index), client)[0]
        with pytest.raises(QuantkldError, match="HTTP 404"):
            fetch_fingerprint(entry, tmp_path / "cache", client)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda entry: entry.update(manifest_sha256="abc"), "SHA-256"),
        (lambda entry: entry.update(status="draft"), "current or superseded"),
        (lambda entry: entry.update(url="ftp://x/"), "http or https"),
        (lambda entry: entry.update(url="https://x/file.json"), "ending in /"),
        (lambda entry: entry.update(id="Bad Id"), "valid fingerprint id"),
    ],
)
def test_bad_index_entries_are_rejected(tmp_path: Path, change: Any, message: str) -> None:
    _, index = publish(tmp_path)
    change(index["fingerprints"][0])
    with pytest.raises(IntegrityError, match=message):
        parse_index(index)


def test_duplicate_ids_are_rejected(tmp_path: Path) -> None:
    _, index = publish(tmp_path)
    index["fingerprints"].append(dict(index["fingerprints"][0]))
    with pytest.raises(IntegrityError, match="twice"):
        parse_index(index)


def test_fingerprint_ids() -> None:
    assert check_fingerprint_id("qwen3-32b@core-1") == "qwen3-32b@core-1"
    assert check_fingerprint_id("gpt-oss-120b@core-1-r2") == "gpt-oss-120b@core-1-r2"
    for bad in ["../x@core-1", "model", "Model@core-1", "m@core"]:
        with pytest.raises(UsageError):
            check_fingerprint_id(bad)
    with pytest.raises(UsageError, match="not in the index"):
        find_entry([], "m@core-1")
