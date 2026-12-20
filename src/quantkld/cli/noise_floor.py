import argparse
from pathlib import Path

from quantkld.cache import cache_root
from quantkld.cli.common import (
    add_index_option,
    add_run_options,
    add_server_options,
    confirm_run,
    open_adapter,
    positive_int,
    resolve_fingerprint,
)
from quantkld.cli.context import Context
from quantkld.compare.runner import ResumeStore, estimate_run, run_key
from quantkld.compare.validity import MIN_EFFECTIVE_K
from quantkld.errors import ExitCode, UsageError
from quantkld.recorder.noise_floor import measure_noise_floor, write_with_noise_floor


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "noise-floor",
        help="measure a fingerprint's noise floor (maintainer)",
        description=(
            "Score the reference server against its own fingerprint and write the noise floor "
            "into a new fingerprint directory."
        ),
    )
    parser.add_argument("--fingerprint", required=True, metavar="ID|PATH")
    add_server_options(parser)
    parser.add_argument("--k", type=positive_int, default=MIN_EFFECTIVE_K, metavar="N")
    add_run_options(parser)
    parser.add_argument("--out", type=Path, required=True, help="new fingerprint directory")
    add_index_option(parser)
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, context: Context) -> int:
    source = Path(args.fingerprint)
    if not source.is_dir():
        raise UsageError("--fingerprint must be a local fingerprint directory for noise-floor")
    fingerprint = resolve_fingerprint(args.fingerprint, args.index, context)
    if args.k > fingerprint.manifest.k_ref:
        raise UsageError(
            f"--k must not exceed the fingerprint's k_ref of {fingerprint.manifest.k_ref}"
        )
    with open_adapter(args, context) as adapter:
        confirm_run(
            estimate_run(fingerprint.records, adapter.capabilities.mode),
            args,
            context,
            "noise floor",
        )
        store = ResumeStore.for_run(
            cache_root(),
            run_key(
                fingerprint.manifest_sha256,
                adapter.name,
                args.model,
                args.k,
                adapter.capabilities.named_ids,
            ),
        )
        noise_floor, _ = measure_noise_floor(
            adapter,
            fingerprint,
            args.k,
            context.date(),
            args.concurrency,
            store,
            context.progress,
            args.server_version,
        )
    _, digest = write_with_noise_floor(fingerprint, source, noise_floor, args.out)
    store.clear()
    print(
        f"noise floor at k={noise_floor.k}: mean KLD {noise_floor.mean_kld:.6f} "
        f"({noise_floor.ci_low:.6f} to {noise_floor.ci_high:.6f}); manifest {digest}"
    )
    return int(ExitCode.SUCCESS)
