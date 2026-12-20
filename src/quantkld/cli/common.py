import argparse
import json
import os
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from quantkld.cache import cache_root
from quantkld.cli.context import Context
from quantkld.compare.runner import Estimate
from quantkld.errors import UsageError
from quantkld.fingerprint.index import (
    DEFAULT_INDEX_URL,
    INDEX_ENV,
    cached_fingerprint_path,
    check_fingerprint_id,
    fetch_fingerprint,
    find_entry,
    load_index,
)
from quantkld.fingerprint.reader import Fingerprint, read_fingerprint
from quantkld.promptset.model import GROUPS
from quantkld.servers.base import ServerAdapter
from quantkld.servers.registry import SERVER_NAMES, create_adapter

LONG_RUN_REQUESTS = 100


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"{text!r} is not an integer") from error
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def positive_float(text: str) -> float:
    try:
        value = float(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number") from error
    if value <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return value


def key_value(text: str) -> tuple[str, str]:
    key, separator, value = text.partition("=")
    if not separator or not key.strip():
        raise argparse.ArgumentTypeError(f"{text!r} is not KEY=VALUE")
    return key.strip(), value.strip()


def add_server_options(parser: argparse.ArgumentParser, required: bool = True) -> None:
    parser.add_argument("--server", choices=SERVER_NAMES, required=required)
    parser.add_argument("--base-url", required=True, help="server address; never written out")
    parser.add_argument("--model", required=True, help="model name the server expects")
    parser.add_argument(
        "--api-key-env", metavar="NAME", help="environment variable that holds the API key"
    )
    parser.add_argument("--timeout", type=positive_float, default=120.0, metavar="SECONDS")


def add_run_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--concurrency", type=positive_int, default=1, metavar="N")
    parser.add_argument("--yes", action="store_true", help="skip the confirmation")
    parser.add_argument(
        "--server-setting",
        type=key_value,
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="setting that changes numerics, such as kv_cache_dtype=fp8; repeatable",
    )
    parser.add_argument("--server-version", help="override the version the server reports")


def add_index_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--index",
        default=None,
        help=f"fingerprint index URL or file; default ${INDEX_ENV} or the published index",
    )


def index_location(argument: str | None) -> str:
    return argument or os.environ.get(INDEX_ENV) or DEFAULT_INDEX_URL


def api_key(args: argparse.Namespace) -> str | None:
    name = args.api_key_env
    if not name:
        return None
    value = os.environ.get(name)
    if not value:
        raise UsageError(f"environment variable {name} is not set")
    return value


@contextmanager
def open_adapter(args: argparse.Namespace, context: Context) -> Iterator[ServerAdapter]:
    adapter = create_adapter(
        args.server,
        args.base_url,
        args.model,
        api_key=api_key(args),
        timeout=args.timeout,
        transport=context.transport,
    )
    try:
        yield adapter
    finally:
        adapter.connection.close()


def parse_groups(text: str | None) -> frozenset[str] | None:
    if text is None:
        return None
    groups = frozenset(part.strip() for part in text.split(",") if part.strip())
    unknown = sorted(groups - set(GROUPS))
    if unknown or not groups:
        raise UsageError(f"--groups takes a comma-separated list of {', '.join(GROUPS)}")
    return groups


def resolve_fingerprint(argument: str, index: str | None, context: Context) -> Fingerprint:
    path = Path(argument)
    if path.is_dir():
        return read_fingerprint(path)
    fingerprint_id = check_fingerprint_id(argument)
    cached = cached_fingerprint_path(cache_root(), fingerprint_id)
    if cached.is_dir():
        return read_fingerprint(cached)
    context.progress(f"fetching fingerprint {fingerprint_id}")
    with context.http_client() as client:
        entry = find_entry(load_index(index_location(index), client), fingerprint_id)
        return read_fingerprint(
            fetch_fingerprint(entry, cache_root(), client), entry.manifest_sha256
        )


def confirm_run(estimate: Estimate, args: argparse.Namespace, context: Context, verb: str) -> None:
    context.progress(
        f"{verb}: {estimate.prompts} prompts, {estimate.positions} scored positions, "
        f"{estimate.requests} requests"
    )
    if args.yes or estimate.requests <= LONG_RUN_REQUESTS:
        return
    if not context.confirm("Continue?"):
        raise UsageError("run not confirmed; add --yes to run without asking")


def print_json(value: Any) -> None:
    sys.stdout.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def print_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    widths = [
        max([len(header), *(len(row[index]) for row in rows)])
        for index, header in enumerate(headers)
    ]
    lines = ["  ".join(cell.ljust(width) for cell, width in zip(headers, widths, strict=True))]
    lines.append("  ".join("-" * width for width in widths))
    lines += [
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True))
        for row in rows
    ]
    sys.stdout.write("\n".join(line.rstrip() for line in lines) + "\n")
