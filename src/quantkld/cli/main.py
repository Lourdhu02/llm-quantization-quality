import argparse
import sys
from collections.abc import Callable, Sequence

from quantkld import __version__
from quantkld.cli import compare, fingerprints, noise_floor, probe, record, report, validate
from quantkld.cli.context import Context
from quantkld.errors import ExitCode, QuantkldError

COMMANDS = (probe, fingerprints, compare, record, noise_floor, validate, report)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quantkld",
        description="Score a quantised model on a server against a reference fingerprint.",
    )
    parser.add_argument("--version", action="version", version=f"quantkld {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    for command in COMMANDS:
        command.add_parser(subparsers)
    return parser


def main(argv: Sequence[str] | None = None, context: Context | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(sys.stderr)
        return int(ExitCode.USAGE)
    handler: Callable[[argparse.Namespace, Context], int] = args.handler
    try:
        return handler(args, context or Context())
    except QuantkldError as error:
        print(f"quantkld: {error}", file=sys.stderr)
        return int(error.exit_code)
    except KeyboardInterrupt:
        print("quantkld: interrupted; run again to resume", file=sys.stderr)
        return int(ExitCode.UNEXPECTED)
    except OSError as error:
        print(f"quantkld: {type(error).__name__}: {error.strerror or error}", file=sys.stderr)
        return int(ExitCode.UNEXPECTED)
