from collections.abc import Sequence
from dataclasses import dataclass

from quantkld.errors import ServerUnsupportedError
from quantkld.jsonfields import JsonObject
from quantkld.servers.base import ServerAdapter

PROBE_TEXT = 'The quick brown fox jumps over the lazy dog. 0123456789 {"key": [1, 2.5]}'
FALLBACK_PROBE_IDS = (1, 2, 3, 4, 5, 6, 7, 8)
PROBE_LENGTH = 8
MIN_EFFECTIVE_K = 20


@dataclass(frozen=True)
class ProbeReport:
    server: str
    mode: str
    experimental: bool
    version: str | None
    tokenize_endpoint: bool
    prompt_logprobs: bool
    token_id_prompts: bool
    requested_k: int
    returned_k: int | None
    named_ids: bool | None
    problems: tuple[str, ...]

    @property
    def usable(self) -> bool:
        if not self.prompt_logprobs:
            return False
        if self.named_ids:
            return True
        return self.returned_k is not None and self.returned_k >= MIN_EFFECTIVE_K

    def to_json(self) -> JsonObject:
        return {
            "server": self.server,
            "mode": self.mode,
            "experimental": self.experimental,
            "version": self.version,
            "tokenize_endpoint": self.tokenize_endpoint,
            "prompt_logprobs": self.prompt_logprobs,
            "token_id_prompts": self.token_id_prompts,
            "requested_k": self.requested_k,
            "returned_k": self.returned_k,
            "named_ids": self.named_ids,
            "usable": self.usable,
            "problems": list(self.problems),
        }


def probe_ids(adapter: ServerAdapter, problems: list[str]) -> tuple[list[int], bool]:
    try:
        ids = adapter.tokenize_text(PROBE_TEXT, add_special_tokens=True)
    except ServerUnsupportedError as error:
        problems.append(f"tokenize: {error}")
        return list(FALLBACK_PROBE_IDS), False
    if len(ids) < 3:
        problems.append("tokenize: probe text gave fewer than 3 tokens")
        return list(FALLBACK_PROBE_IDS), True
    return ids[:PROBE_LENGTH], True


def probe_server(adapter: ServerAdapter, k: int = MIN_EFFECTIVE_K) -> ProbeReport:
    problems: list[str] = []
    version = adapter.server_version()
    if version is None:
        problems.append(f"version: not reported on {adapter.capabilities.version_source}")
    ids, has_tokenizer = probe_ids(adapter, problems)
    positions = list(range(1, len(ids)))
    named = (
        [[ids[position], 0] for position in positions] if adapter.capabilities.named_ids else None
    )
    prompt_logprobs = False
    returned_k: int | None = None
    named_ok: bool | None = None
    try:
        replies = adapter.score_prompt(ids, positions, k, named)
    except ServerUnsupportedError as error:
        problems.append(f"prompt logprobs: {error}")
    else:
        prompt_logprobs = len(replies) == len(positions)
        if not prompt_logprobs:
            problems.append("prompt logprobs: some positions were not returned")
        if replies:
            returned_k = min(reply.top_count for reply in replies.values())
            if returned_k < k:
                problems.append(f"only {returned_k} of {k} requested alternatives returned")
        if named is not None:
            named_ok = all(
                all(token_id in replies[position].alternatives for token_id in row)
                for position, row in zip(positions, named, strict=True)
                if position in replies
            )
            if not named_ok:
                problems.append("named ids: not every requested id was returned")
    return ProbeReport(
        server=adapter.name,
        mode=adapter.capabilities.mode.value,
        experimental=adapter.capabilities.experimental,
        version=version,
        tokenize_endpoint=has_tokenizer,
        prompt_logprobs=prompt_logprobs,
        token_id_prompts=prompt_logprobs,
        requested_k=k,
        returned_k=returned_k,
        named_ids=named_ok,
        problems=tuple(problems),
    )


def suggest_server(reports: Sequence[ProbeReport]) -> str | None:
    usable = [report for report in reports if report.usable]
    stable = [report for report in usable if not report.experimental]
    chosen = stable or usable
    return chosen[0].server if chosen else None
