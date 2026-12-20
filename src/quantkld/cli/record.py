import argparse
from pathlib import Path

from quantkld.checksums import is_sha256_hex, sha256_file, sha256_listing
from quantkld.cli.common import (
    add_run_options,
    add_server_options,
    confirm_run,
    open_adapter,
    positive_int,
)
from quantkld.cli.context import Context
from quantkld.compare.runner import Estimate
from quantkld.errors import ExitCode, UsageError
from quantkld.fingerprint.index import check_fingerprint_id
from quantkld.fingerprint.model import MIN_K_REF, ModelInfo
from quantkld.promptset.loader import load_prompt_set, resolve_prompt_set_path
from quantkld.promptset.model import PromptSet
from quantkld.recorder.record import RecordRequest, record_fingerprint
from quantkld.report.result import slug


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "record",
        help="record a reference fingerprint (maintainer)",
        description="Record a reference fingerprint from a full-precision model on a server.",
    )
    add_server_options(parser)
    add_run_options(parser)
    parser.add_argument("--prompt-set", required=True, metavar="NAME|PATH")
    parser.add_argument("--prompts-dir", type=Path, default=Path("prompts"))
    parser.add_argument("--model-revision", required=True, metavar="SHA")
    parser.add_argument("--model-id", help="model repository id; defaults to --model")
    parser.add_argument("--precision", default="BF16", help="data type the reference ran in")
    parser.add_argument("--licence", required=True, help="licence identifier of the model")
    parser.add_argument("--k-ref", type=positive_int, default=MIN_K_REF, metavar="N")
    parser.add_argument(
        "--tokenizer-file",
        type=Path,
        action="append",
        default=[],
        help="tokenizer file to checksum; repeatable",
    )
    parser.add_argument("--tokenizer-sha256", help="checksum of the tokenizer files")
    parser.add_argument("--tokenizer-id")
    parser.add_argument("--tokenizer-revision")
    parser.add_argument("--chat-template-file", type=Path)
    parser.add_argument("--chat-template-sha256")
    parser.add_argument("--fingerprint-id", help="defaults to <model-short-name>@<prompt-set>")
    parser.add_argument(
        "--batch-invariant",
        action="store_true",
        help="the server ran one request at a time or in batch-invariant mode",
    )
    parser.add_argument("--hardware")
    parser.add_argument("--out", type=Path, required=True, help="new fingerprint directory")
    parser.set_defaults(handler=run)


def checksum_option(files: list[Path], digest: str | None, name: str) -> str | None:
    if files and digest:
        raise UsageError(f"give either --{name}-file or --{name}-sha256, not both")
    if digest:
        if not is_sha256_hex(digest.lower()):
            raise UsageError(f"--{name}-sha256 must be a SHA-256 hex digest")
        return digest.lower()
    if not files:
        return None
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        raise UsageError(f"--{name}-file not found: {', '.join(missing)}")
    if len(files) == 1:
        return sha256_file(files[0])
    return sha256_listing((path.name, sha256_file(path)) for path in files)


def build_request(
    args: argparse.Namespace, prompt_set: PromptSet, context: Context
) -> RecordRequest:
    tokenizer_sha256 = checksum_option(args.tokenizer_file, args.tokenizer_sha256, "tokenizer")
    if tokenizer_sha256 is None:
        raise UsageError("--tokenizer-file or --tokenizer-sha256 is required")
    template_files = [args.chat_template_file] if args.chat_template_file else []
    chat_template_sha256 = checksum_option(
        template_files, args.chat_template_sha256, "chat-template"
    )
    has_chat = any(prompt.kind == "chat" for prompt in prompt_set.prompts)
    if has_chat and chat_template_sha256 is None:
        raise UsageError("the prompt set has chat prompts; give --chat-template-file or -sha256")
    model_id = args.model_id or args.model
    fingerprint_id = args.fingerprint_id or (
        f"{slug(model_id.split('/')[-1])}@{prompt_set.full_name}"
    )
    return RecordRequest(
        fingerprint_id=check_fingerprint_id(fingerprint_id),
        model=ModelInfo(
            id=model_id,
            revision=args.model_revision,
            precision=args.precision,
            licence=args.licence,
        ),
        tokenizer_sha256=tokenizer_sha256,
        chat_template_sha256=chat_template_sha256,
        created=context.date(),
        k_ref=args.k_ref,
        tokenizer_id=args.tokenizer_id,
        tokenizer_revision=args.tokenizer_revision,
        batch_invariant=args.batch_invariant,
        hardware=args.hardware,
        server_settings=dict(args.server_setting),
        server_version=args.server_version,
        concurrency=args.concurrency,
    )


def run(args: argparse.Namespace, context: Context) -> int:
    prompt_set = load_prompt_set(resolve_prompt_set_path(args.prompt_set, args.prompts_dir))
    request = build_request(args, prompt_set, context)
    with open_adapter(args, context) as adapter:
        estimate = Estimate(
            prompts=len(prompt_set.prompts), positions=0, requests=len(prompt_set.prompts)
        )
        confirm_run(estimate, args, context, "record")
        manifest, digest = record_fingerprint(
            adapter, prompt_set, request, args.out, context.progress
        )
    print(
        f"fingerprint {manifest.fingerprint_id}: {manifest.prompt_count} prompts, "
        f"{manifest.scored_positions} scored positions, manifest {digest}"
    )
    return int(ExitCode.SUCCESS)
