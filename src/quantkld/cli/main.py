import argparse
import sys
from collections.abc import Sequence

from quantkld import __version__
from quantkld.errors import ExitCode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quantkld",
        description="Score a quantised model on a server against a reference fingerprint.",
    )
    parser.add_argument("--version", action="version", version=f"quantkld {__version__}")
    parser.add_subparsers(dest="command", metavar="COMMAND")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(sys.stderr)
        return int(ExitCode.USAGE)
    return int(ExitCode.SUCCESS)
