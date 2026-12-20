import argparse

from quantkld.cache import cache_root
from quantkld.cli.common import add_index_option, index_location, print_json, print_table
from quantkld.cli.context import Context
from quantkld.errors import ExitCode
from quantkld.fingerprint.index import (
    IndexEntry,
    check_fingerprint_id,
    fetch_fingerprint,
    find_entry,
    load_index,
)


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "fingerprints",
        help="list or fetch published fingerprints",
        description="List or fetch published fingerprints.",
    )
    commands = parser.add_subparsers(dest="fingerprints_command", metavar="ACTION", required=True)
    listing = commands.add_parser("list", help="list fingerprints in the index")
    add_index_option(listing)
    listing.add_argument("--model", help="only models whose id contains this text")
    listing.add_argument("--json", action="store_true", help="print JSON on stdout")
    listing.set_defaults(handler=run_list)
    fetch = commands.add_parser("fetch", help="download a fingerprint into the cache")
    fetch.add_argument("fingerprint_id", metavar="ID")
    add_index_option(fetch)
    fetch.set_defaults(handler=run_fetch)


def entry_json(entry: IndexEntry) -> dict[str, object]:
    return {
        "id": entry.id,
        "model_id": entry.model_id,
        "model_revision": entry.model_revision,
        "precision": entry.precision,
        "licence": entry.licence,
        "prompt_set": entry.prompt_set,
        "k_ref": entry.k_ref,
        "status": entry.status,
        "noise_floor": entry.noise_floor,
        "manifest_sha256": entry.manifest_sha256,
    }


def run_list(args: argparse.Namespace, context: Context) -> int:
    with context.http_client() as client:
        entries = load_index(index_location(args.index), client)
    if args.model:
        needle = args.model.lower()
        entries = [entry for entry in entries if needle in entry.model_id.lower()]
    if args.json:
        print_json([entry_json(entry) for entry in entries])
        return int(ExitCode.SUCCESS)
    if not entries:
        print("no fingerprints found")
        return int(ExitCode.SUCCESS)
    print_table(
        ("ID", "Model", "Revision", "Precision", "k_ref", "Prompt set", "Noise floor", "Status"),
        [
            (
                entry.id,
                entry.model_id,
                entry.model_revision[:12],
                entry.precision,
                str(entry.k_ref),
                entry.prompt_set,
                "measured" if entry.noise_floor else "not measured",
                entry.status,
            )
            for entry in entries
        ],
    )
    return int(ExitCode.SUCCESS)


def run_fetch(args: argparse.Namespace, context: Context) -> int:
    fingerprint_id = check_fingerprint_id(args.fingerprint_id)
    with context.http_client() as client:
        entry = find_entry(load_index(index_location(args.index), client), fingerprint_id)
        path = fetch_fingerprint(entry, cache_root(), client)
    print(path)
    return int(ExitCode.SUCCESS)
