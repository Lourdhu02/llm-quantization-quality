import hashlib
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

READ_CHUNK_BYTES = 1 << 20
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(READ_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json_bytes(value: Any) -> bytes:
    text = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return text.encode("utf-8")


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def sha256_listing(entries: Iterable[tuple[str, str]]) -> str:
    lines = [f"{digest}  {name}\n" for name, digest in sorted(entries)]
    return sha256_bytes("".join(lines).encode("utf-8"))


def is_sha256_hex(text: object) -> bool:
    return isinstance(text, str) and SHA256_PATTERN.fullmatch(text) is not None
