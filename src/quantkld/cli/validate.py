import argparse
from pathlib import Path

from quantkld.cli.common import print_json
from quantkld.cli.context import Context
from quantkld.errors import ExitCode, UsageError
from quantkld.fingerprint.reader import read_fingerprint
from quantkld.report.validate import load_result_file, submission_problems


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "validate",
        help="check a result file or fingerprint offline",
        description="Check a result file or a fingerprint directory without network access.",
    )
    parser.add_argument("path", type=Path)
    parser.add_argument("--manifest-sha256", help="published SHA-256 of the fingerprint manifest")
    parser.add_argument("--json", action="store_true", help="print JSON on stdout")
    parser.set_defaults(handler=run)


def validate_fingerprint(args: argparse.Namespace) -> int:
    fingerprint = read_fingerprint(args.path, args.manifest_sha256)
    manifest = fingerprint.manifest
    report = {
        "kind": "fingerprint",
        "id": manifest.fingerprint_id,
        "format_version": manifest.format_version,
        "manifest_sha256": fingerprint.manifest_sha256,
        "prompts": manifest.prompt_count,
        "scored_positions": manifest.scored_positions,
        "noise_floor": manifest.noise_floor is not None,
        "problems": [],
    }
    if args.json:
        print_json(report)
    else:
        print(
            f"fingerprint {manifest.fingerprint_id}: ok, format {manifest.format_version}, "
            f"{manifest.prompt_count} prompts, {manifest.scored_positions} scored positions, "
            f"manifest {fingerprint.manifest_sha256}"
        )
    return int(ExitCode.SUCCESS)


def validate_result(args: argparse.Namespace) -> int:
    _, record = load_result_file(args.path)
    problems = submission_problems(record)
    if args.json:
        print_json({"kind": "result", "file": args.path.name, "problems": problems})
    else:
        verdict = "ok" if not problems else "not accepted: " + "; ".join(problems)
        print(f"result {args.path.name}: {verdict}")
    return int(ExitCode.INVALID_RUN if problems else ExitCode.SUCCESS)


def run(args: argparse.Namespace, context: Context) -> int:
    if args.path.is_dir():
        return validate_fingerprint(args)
    if args.path.is_file():
        return validate_result(args)
    raise UsageError(f"{args.path} is neither a result file nor a fingerprint directory")
