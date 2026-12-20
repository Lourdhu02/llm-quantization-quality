import argparse
from pathlib import Path

from quantkld.cache import cache_root
from quantkld.cli.common import (
    add_index_option,
    add_run_options,
    add_server_options,
    confirm_run,
    key_value,
    open_adapter,
    parse_groups,
    positive_int,
    print_json,
    resolve_fingerprint,
)
from quantkld.cli.context import Context
from quantkld.compare.runner import ResumeStore, collect_replies, estimate_run, run_key
from quantkld.compare.scoring import score_replies
from quantkld.compare.validity import MIN_EFFECTIVE_K, check_effective_k, run_problems
from quantkld.errors import ExitCode, MismatchError, ServerUnsupportedError, UsageError
from quantkld.fingerprint.reader import Fingerprint
from quantkld.promptset.loader import load_prompt_set
from quantkld.report.result import (
    QUANT_FORMATS,
    RunMetadata,
    build_result,
    missing_metadata,
    write_result,
)
from quantkld.report.summary import format_summary
from quantkld.servers.base import ServerAdapter


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "compare",
        help="score a quant on a server against a fingerprint",
        description="Score a quant on a server against a reference fingerprint.",
    )
    parser.add_argument("--fingerprint", required=True, metavar="ID|PATH")
    add_server_options(parser)
    parser.add_argument("--k", type=positive_int, default=MIN_EFFECTIVE_K, metavar="N")
    add_run_options(parser)
    parser.add_argument("--groups", help="comma-separated prompt groups; marks the run partial")
    parser.add_argument("--quant-format", choices=QUANT_FORMATS)
    parser.add_argument("--quant-source", help="repository id and revision, or file name and hash")
    parser.add_argument("--quant-id", help="short name used in the result file name")
    parser.add_argument(
        "--quant-setting",
        type=key_value,
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="bits, group size, method or calibration data; repeatable",
    )
    parser.add_argument("--hardware", help="accelerator, count and driver or runtime version")
    parser.add_argument("--submitter", help="GitHub handle for credit")
    parser.add_argument("--prompt-set", type=Path, help="prompt-set directory to check")
    parser.add_argument("--out", type=Path, default=Path(), help="result file or directory")
    parser.add_argument("--json", action="store_true", help="print the result JSON on stdout")
    add_index_option(parser)
    parser.set_defaults(handler=run)


def check_tokenizer(adapter: ServerAdapter, fingerprint: Fingerprint) -> str:
    tokenizer = fingerprint.manifest.tokenizer
    try:
        ids = adapter.tokenize_text(tokenizer.probe_text, add_special_tokens=False)
    except ServerUnsupportedError:
        return "unavailable"
    if tuple(ids) != tokenizer.probe_ids:
        raise MismatchError(
            "the server tokenises the probe text differently from the fingerprint; "
            "the model or tokenizer does not match"
        )
    return "matched"


def check_prompt_set(path: Path | None, fingerprint: Fingerprint) -> str:
    if path is None:
        return "not_checked"
    prompt_set = load_prompt_set(path)
    expected = fingerprint.manifest.prompt_set
    if (prompt_set.name, prompt_set.version, prompt_set.sha256) != (
        expected.name,
        expected.version,
        expected.sha256,
    ):
        raise MismatchError(
            f"prompt set {prompt_set.full_name} does not match the fingerprint's "
            f"{expected.full_name}"
        )
    return "matched"


def run(args: argparse.Namespace, context: Context) -> int:
    groups = parse_groups(args.groups)
    fingerprint = resolve_fingerprint(args.fingerprint, args.index, context)
    if args.k > fingerprint.manifest.k_ref:
        raise UsageError(
            f"--k must not exceed the fingerprint's k_ref of {fingerprint.manifest.k_ref}"
        )
    checks = {"prompt_set": check_prompt_set(args.prompt_set, fingerprint)}
    records = [record for record in fingerprint.records if groups is None or record.group in groups]
    with open_adapter(args, context) as adapter:
        checks["tokenizer"] = check_tokenizer(adapter, fingerprint)
        confirm_run(estimate_run(records, adapter.capabilities.mode), args, context, "compare")
        named = adapter.capabilities.named_ids
        store = ResumeStore.for_run(
            cache_root(),
            run_key(fingerprint.manifest_sha256, adapter.name, args.model, args.k, named),
        )
        replies = collect_replies(
            adapter, records, args.k, args.concurrency, store, context.progress
        )
        comparison = score_replies(records, replies, args.k)
        check_effective_k(comparison, named)
        metadata = RunMetadata(
            measured=context.date(),
            quant_format=args.quant_format,
            quant_source=args.quant_source,
            quant_id=args.quant_id,
            quant_settings=dict(args.quant_setting),
            server_settings=dict(args.server_setting),
            server_version=args.server_version or adapter.server_version(),
            hardware=args.hardware,
            submitter=args.submitter,
            partial=groups is not None,
        )
        problems = run_problems(comparison, missing_metadata(metadata))
        result = build_result(
            fingerprint,
            comparison,
            adapter.name,
            adapter.capabilities.mode.value,
            metadata,
            problems,
            checks,
        )
    path = write_result(result, args.out)
    store.clear()
    context.progress(f"wrote {path.name}")
    if args.json:
        print_json(result)
    else:
        print(format_summary(result), end="")
    return int(ExitCode.SUCCESS if result["valid"] else ExitCode.INVALID_RUN)
