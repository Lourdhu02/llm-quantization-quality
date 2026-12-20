import argparse
from pathlib import Path

from quantkld.cli.context import Context
from quantkld.errors import ExitCode
from quantkld.report.build import build_report


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "report",
        help="build the results tables and static page",
        description="Build the Markdown table and the static page from result files.",
    )
    parser.add_argument("results_dir", type=Path, metavar="RESULTS_DIR")
    parser.add_argument("--out", type=Path, default=Path("site"), help="output directory")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace, context: Context) -> int:
    built = build_report(args.results_dir, args.out)
    print(
        f"{built.results} result files, {built.rows} rows in the table; wrote "
        f"{built.markdown.name} and {built.html.name}"
    )
    return int(ExitCode.SUCCESS)
