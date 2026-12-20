from collections.abc import Mapping, Sequence
from typing import Any

from quantkld.jsonfields import JsonObject
from quantkld.servers.base import (
    Capabilities,
    Mode,
    PositionLogprobs,
    ServerAdapter,
    as_list,
    as_logprob,
    as_mapping,
    as_token_id,
    reply_error,
    token_list,
)

NAME = "vllm"


def parse_prompt_entry(
    entry: Mapping[str, Any], position: int, actual_id: int, k: int
) -> PositionLogprobs:
    alternatives: dict[int, float] = {}
    top_count = 0
    for key, value in entry.items():
        token_id = as_token_id(key, NAME)
        details = as_mapping(value, NAME, f"prompt_logprobs[{position}][{key}]")
        alternatives[token_id] = as_logprob(details.get("logprob"), NAME)
        rank = details.get("rank")
        if not isinstance(rank, int) or isinstance(rank, bool) or rank <= k:
            top_count += 1
    return PositionLogprobs(
        position=position,
        actual_logprob=alternatives.get(actual_id),
        alternatives=alternatives,
        top_count=top_count,
    )


class VllmAdapter(ServerAdapter):
    capabilities = Capabilities(
        name=NAME,
        mode=Mode.PROMPT,
        max_k=None,
        named_ids=False,
        token_id_prompts=True,
        tokenize_endpoint="/tokenize",
        version_source="/version",
    )

    def request_settings(self, k: int) -> JsonObject:
        return {
            "endpoint": "/v1/completions",
            "temperature": 0.0,
            "max_tokens": 1,
            "prompt_logprobs": k,
        }

    def score_prompt(
        self,
        token_ids: Sequence[int],
        positions: Sequence[int],
        k: int,
        named_ids: Sequence[Sequence[int]] | None = None,
    ) -> dict[int, PositionLogprobs]:
        self.check_k(k)
        body: JsonObject = {
            "model": self.model,
            "prompt": list(token_ids),
            "max_tokens": 1,
            "temperature": 0.0,
            "prompt_logprobs": k,
        }
        reply = as_mapping(self.connection.post_json("/v1/completions", body), NAME, "reply")
        choices = as_list(reply.get("choices"), NAME, "choices")
        if not choices:
            raise reply_error(NAME, "no choices returned")
        choice = as_mapping(choices[0], NAME, "choices[0]")
        if choice.get("prompt_logprobs") is None:
            raise reply_error(NAME, "no prompt_logprobs returned; the server may be too old")
        entries = as_list(choice.get("prompt_logprobs"), NAME, "prompt_logprobs")
        result: dict[int, PositionLogprobs] = {}
        for position in positions:
            if position >= len(entries) or entries[position] is None:
                continue
            entry = as_mapping(entries[position], NAME, f"prompt_logprobs[{position}]")
            result[position] = parse_prompt_entry(entry, position, token_ids[position], k)
        return result

    def server_version(self) -> str | None:
        return self.optional_version("/version", "version")

    def tokenize_text(self, text: str, add_special_tokens: bool) -> list[int]:
        body: JsonObject = {
            "model": self.model,
            "prompt": text,
            "add_special_tokens": add_special_tokens,
        }
        return token_list(self.connection.post_json("/tokenize", body), NAME)

    def tokenize_chat(
        self,
        messages: Sequence[JsonObject],
        tools: Sequence[JsonObject],
        add_generation_prompt: bool,
        continue_final_message: bool,
    ) -> list[int]:
        body: JsonObject = {
            "model": self.model,
            "messages": list(messages),
            "add_generation_prompt": add_generation_prompt,
            "continue_final_message": continue_final_message,
            "add_special_tokens": False,
        }
        if tools:
            body["tools"] = list(tools)
        return token_list(self.connection.post_json("/tokenize", body), NAME)
