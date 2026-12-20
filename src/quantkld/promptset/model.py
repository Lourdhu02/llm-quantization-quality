from dataclasses import dataclass, field
from typing import Literal

from quantkld.errors import UsageError
from quantkld.jsonfields import JsonObject

GROUPS = ("code", "chat", "tool_call_json", "long_document")
ALLOWED_LICENCES = frozenset(
    {
        "CC0-1.0",
        "CC-BY-4.0",
        "MIT",
        "Apache-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "public-domain",
    }
)
ROLES = frozenset({"system", "user", "assistant", "tool"})


class PromptSetError(UsageError):
    pass


@dataclass(frozen=True)
class Prompt:
    prompt_id: str
    group: str
    kind: Literal["text", "chat"]
    source: str
    licence: str
    text: str | None = None
    messages: tuple[JsonObject, ...] = field(default=())
    tools: tuple[JsonObject, ...] = field(default=())


@dataclass(frozen=True)
class PromptSet:
    name: str
    version: int
    sha256: str
    prompts: tuple[Prompt, ...]

    @property
    def full_name(self) -> str:
        return f"{self.name}-{self.version}"

    def in_groups(self, groups: frozenset[str]) -> tuple[Prompt, ...]:
        return tuple(prompt for prompt in self.prompts if prompt.group in groups)
