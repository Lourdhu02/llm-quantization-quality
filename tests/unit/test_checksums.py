import hashlib
from pathlib import Path

from quantkld.checksums import (
    canonical_json_bytes,
    is_sha256_hex,
    sha256_bytes,
    sha256_file,
    sha256_json,
    sha256_listing,
)


def test_sha256_file_matches_hashlib(tmp_path: Path) -> None:
    payload = b"abc" * 1_000_000
    path = tmp_path / "blob.bin"
    path.write_bytes(payload)
    assert sha256_file(path) == hashlib.sha256(payload).hexdigest()


def test_canonical_json_ignores_key_order_and_whitespace() -> None:
    assert canonical_json_bytes({"b": 1, "a": [1, 2]}) == b'{"a":[1,2],"b":1}'
    assert sha256_json({"b": 1, "a": "x"}) == sha256_json({"a": "x", "b": 1})


def test_canonical_json_keeps_unicode_as_utf8() -> None:
    assert canonical_json_bytes({"text": "caf\u00e9"}) == '{"text":"caf\u00e9"}'.encode()


def test_listing_digest_is_independent_of_input_order() -> None:
    first = sha256_listing([("b.json", "1" * 64), ("a.json", "2" * 64)])
    second = sha256_listing([("a.json", "2" * 64), ("b.json", "1" * 64)])
    assert first == second
    expected = sha256_bytes(f"{'2' * 64}  a.json\n{'1' * 64}  b.json\n".encode())
    assert first == expected


def test_is_sha256_hex() -> None:
    assert is_sha256_hex("a" * 64)
    assert not is_sha256_hex("A" * 64)
    assert not is_sha256_hex("a" * 63)
    assert not is_sha256_hex(None)
