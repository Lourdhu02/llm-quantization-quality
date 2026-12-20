import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from quantkld.checksums import is_sha256_hex, sha256_bytes
from quantkld.errors import IntegrityError, QuantkldError, UsageError
from quantkld.fingerprint.model import MANIFEST_DIGEST_NAME, MANIFEST_NAME
from quantkld.fingerprint.reader import (
    DEFAULT_MAX_FILE_BYTES,
    MAX_MANIFEST_BYTES,
    check_file_list,
    load_manifest,
    read_fingerprint,
)
from quantkld.jsonfields import FieldReader, JsonObject

DEFAULT_INDEX_URL = (
    "https://raw.githubusercontent.com/Lourdhu02/llm-quantization-quality/main/"
    "fingerprints/index.json"
)
INDEX_ENV = "QUANTKLD_INDEX"
INDEX_FORMAT = 1
MAX_INDEX_BYTES = 4 * 1024 * 1024
FINGERPRINT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]*@[a-z][a-z0-9_]*-[1-9][0-9]*(-r[0-9]+)?$")
STATUSES = frozenset({"current", "superseded"})


class FetchError(QuantkldError):
    pass


@dataclass(frozen=True)
class IndexEntry:
    id: str
    model_id: str
    model_revision: str
    precision: str
    licence: str
    prompt_set: str
    k_ref: int
    url: str
    manifest_sha256: str
    status: str
    noise_floor: JsonObject | None


def check_fingerprint_id(fingerprint_id: str) -> str:
    if not FINGERPRINT_ID.fullmatch(fingerprint_id):
        raise UsageError(
            f"'{fingerprint_id}' is not a fingerprint id such as qwen3-32b@core-1 or a directory"
        )
    return fingerprint_id


def check_download_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.netloc or not parts.path.endswith("/"):
        raise IntegrityError("index entry url must be an http or https directory URL ending in /")
    return url


def parse_entry(fields: FieldReader) -> IndexEntry:
    manifest_sha256 = fields.string("manifest_sha256")
    if not is_sha256_hex(manifest_sha256):
        raise fields.fail("manifest_sha256", "must be a SHA-256 digest")
    status = fields.string("status")
    if status not in STATUSES:
        raise fields.fail("status", "must be current or superseded")
    noise_floor = fields.raw("noise_floor") if fields.has("noise_floor") else None
    if noise_floor is not None and not isinstance(noise_floor, dict):
        raise fields.fail("noise_floor", "must be an object or null")
    fingerprint_id = fields.string("id")
    if not FINGERPRINT_ID.fullmatch(fingerprint_id):
        raise fields.fail("id", "is not a valid fingerprint id")
    return IndexEntry(
        id=fingerprint_id,
        model_id=fields.string("model_id"),
        model_revision=fields.string("model_revision"),
        precision=fields.string("precision"),
        licence=fields.string("licence"),
        prompt_set=fields.string("prompt_set"),
        k_ref=fields.integer("k_ref"),
        url=check_download_url(fields.string("url")),
        manifest_sha256=manifest_sha256,
        status=status,
        noise_floor=noise_floor,
    )


def parse_index(data: Any) -> list[IndexEntry]:
    fields = FieldReader(data, "index", IntegrityError)
    if fields.integer("index_format") != INDEX_FORMAT:
        raise fields.fail("index_format", f"must be {INDEX_FORMAT}")
    entries = [parse_entry(entry) for entry in fields.object_list("fingerprints")]
    ids = [entry.id for entry in entries]
    if len(set(ids)) != len(ids):
        raise IntegrityError("index lists a fingerprint id twice")
    return entries


def download(client: httpx.Client, url: str, limit: int) -> bytes:
    try:
        with client.stream("GET", url) as response:
            if response.status_code >= 400:
                raise FetchError(f"download failed with HTTP {response.status_code}")
            declared = response.headers.get("content-length")
            if declared is not None and declared.isdigit() and int(declared) > limit:
                raise IntegrityError(f"download is larger than the limit of {limit} bytes")
            chunks: list[bytes] = []
            received = 0
            for chunk in response.iter_bytes():
                received += len(chunk)
                if received > limit:
                    raise IntegrityError(f"download is larger than the limit of {limit} bytes")
                chunks.append(chunk)
    except httpx.HTTPError as error:
        raise FetchError(f"download failed: {type(error).__name__}") from error
    return b"".join(chunks)


def load_index(location: str, client: httpx.Client) -> list[IndexEntry]:
    if urlsplit(location).scheme in {"http", "https"}:
        raw = download(client, location, MAX_INDEX_BYTES)
    else:
        path = Path(location)
        if not path.is_file():
            raise UsageError(f"fingerprint index {location} not found")
        if path.stat().st_size > MAX_INDEX_BYTES:
            raise IntegrityError("fingerprint index is too large")
        raw = path.read_bytes()
    try:
        return parse_index(json.loads(raw.decode("utf-8")))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise IntegrityError(f"fingerprint index is not valid UTF-8 JSON: {error}") from error


def find_entry(entries: list[IndexEntry], fingerprint_id: str) -> IndexEntry:
    for entry in entries:
        if entry.id == fingerprint_id:
            return entry
    raise UsageError(f"fingerprint {fingerprint_id} is not in the index")


def cached_fingerprint_path(cache: Path, fingerprint_id: str) -> Path:
    return cache / "fingerprints" / check_fingerprint_id(fingerprint_id)


def fetch_fingerprint(
    entry: IndexEntry,
    cache: Path,
    client: httpx.Client,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> Path:
    target = cached_fingerprint_path(cache, entry.id)
    if target.is_dir():
        try:
            read_fingerprint(target, entry.manifest_sha256, max_file_bytes)
        except IntegrityError:
            shutil.rmtree(target)
        else:
            return target
    partial = target.with_name(f"{entry.id}.partial")
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    manifest_bytes = download(client, entry.url + MANIFEST_NAME, MAX_MANIFEST_BYTES)
    if sha256_bytes(manifest_bytes) != entry.manifest_sha256:
        shutil.rmtree(partial, ignore_errors=True)
        raise IntegrityError("downloaded manifest.json does not match the index SHA-256")
    (partial / MANIFEST_NAME).write_bytes(manifest_bytes)
    (partial / MANIFEST_DIGEST_NAME).write_bytes(
        f"{entry.manifest_sha256}  {MANIFEST_NAME}\n".encode()
    )
    try:
        manifest, _ = load_manifest(partial, entry.manifest_sha256)
        prompts_entry, topk_entries = check_file_list(manifest)
        for file_entry in [prompts_entry, *topk_entries]:
            if file_entry.bytes > max_file_bytes:
                raise IntegrityError(f"{file_entry.path} is larger than the size limit")
            data = download(client, entry.url + file_entry.path, file_entry.bytes)
            if len(data) != file_entry.bytes or sha256_bytes(data) != file_entry.sha256:
                raise IntegrityError(f"{file_entry.path} does not match the manifest")
            (partial / file_entry.path).write_bytes(data)
        read_fingerprint(partial, entry.manifest_sha256, max_file_bytes)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    partial.replace(target)
    return target
