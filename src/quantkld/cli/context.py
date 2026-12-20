import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx


def ask_on_terminal(question: str) -> bool:
    if not sys.stdin.isatty():
        return False
    answer = input(f"{question} [y/N] ")
    return answer.strip().lower() in {"y", "yes"}


def progress_to_stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


@dataclass
class Context:
    transport: httpx.BaseTransport | None = None
    today: str | None = None
    confirm: Callable[[str], bool] = field(default=ask_on_terminal)
    progress: Callable[[str], None] = field(default=progress_to_stderr)

    def date(self) -> str:
        return self.today or datetime.now(UTC).date().isoformat()

    def http_client(self, timeout: float = 120.0) -> httpx.Client:
        return httpx.Client(
            transport=self.transport, timeout=timeout, follow_redirects=True, trust_env=True
        )
