import argparse

from quantkld.cli.common import add_server_options, open_adapter, positive_int, print_json
from quantkld.cli.context import Context
from quantkld.errors import ExitCode
from quantkld.servers.probe import MIN_EFFECTIVE_K, ProbeReport, probe_server, suggest_server
from quantkld.servers.registry import SERVER_NAMES


def add_parser(subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    parser = subparsers.add_parser(
        "probe", help="ask a server what it supports", description="Ask a server what it supports."
    )
    add_server_options(parser, required=False)
    parser.add_argument("--k", type=positive_int, default=MIN_EFFECTIVE_K, metavar="N")
    parser.add_argument("--json", action="store_true", help="print JSON on stdout")
    parser.set_defaults(handler=run)


def yes_no(value: bool | None) -> str:
    if value is None:
        return "n/a"
    return "yes" if value else "no"


def print_report(report: ProbeReport) -> None:
    lines = [
        f"server: {report.server} ({report.mode}{', experimental' if report.experimental else ''})",
        f"  version: {report.version or 'not reported'}",
        f"  prompt logprobs: {yes_no(report.prompt_logprobs)}",
        f"  token-id prompts: {yes_no(report.token_id_prompts)}",
        f"  alternatives returned: {report.returned_k} of {report.requested_k} requested",
        f"  named-id scoring: {yes_no(report.named_ids)}",
        f"  tokenize endpoint: {yes_no(report.tokenize_endpoint)}",
        f"  usable: {yes_no(report.usable)}",
    ]
    lines += [f"  problem: {problem}" for problem in report.problems]
    print("\n".join(lines))


def run(args: argparse.Namespace, context: Context) -> int:
    names = [args.server] if args.server else list(SERVER_NAMES)
    reports: list[ProbeReport] = []
    for name in names:
        args.server = name
        with open_adapter(args, context) as adapter:
            reports.append(probe_server(adapter, args.k))
    suggestion = suggest_server(reports)
    if args.json:
        print_json({"reports": [report.to_json() for report in reports], "suggested": suggestion})
    else:
        for report in reports:
            print_report(report)
        if len(reports) > 1:
            print(f"suggested --server: {suggestion or 'none'}")
    return int(ExitCode.SUCCESS if suggestion else ExitCode.SERVER_UNSUPPORTED)
