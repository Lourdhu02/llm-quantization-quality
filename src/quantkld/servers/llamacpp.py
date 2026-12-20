import math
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

NAME = "llamacpp"


def entry_logprob(entry: Mapping[str, Any]) -> float:
    if "logprob" in entry:
        return as_logprob(entry["logprob"], NAME)
    probability = entry.get("prob")
    if isinstance(probability, bool) or not isinstance(probability, int | float):
        raise reply_error(NAME, "alternative has neither logprob nor prob")
    if not 0.0 < float(probability) <= 1.0:
        raise reply_error(NAME, f"probability {probability!r} is outside (0, 1]")
    return math.log(float(probability))


def parse_alternatives(first: Mapping[str, Any]) -> list[Any]:
    for key in ("top_logprobs", "top_probs", "probs"):
        if key in first:
            return as_list(first[key], NAME, key)
    raise reply_error(NAME, "no top_logprobs in completion_probabilities; set n_probs")


class LlamacppAdapter(ServerAdapter):
    capabilities = Capabilities(
        name=NAME,
        mode=Mode.PER_POSITION,
        max_k=None,
        named_ids=False,
        token_id_prompts=True,
        tokenize_endpoint="/tokenize",
        version_source="/props",
        experimental=True,
    )

    def request_settings(self, k: int) -> JsonObject:
        return {
            "endpoint": "/completion",
            "temperature": -1.0,
            "n_predict": 1,
            "n_probs": k,
            "cache_prompt": True,
            "post_sampling_probs": False,
        }

    def score_position(self, token_ids: Sequence[int], position: int, k: int) -> PositionLogprobs:
        body: JsonObject = {
            "prompt": list(token_ids[:position]),
            "n_predict": 1,
            "n_probs": k,
            "temperature": -1.0,
            "cache_prompt": True,
            "post_sampling_probs": False,
        }
        reply = as_mapping(self.connection.post_json("/completion", body), NAME, "reply")
        probabilities = as_list(
            reply.get("completion_probabilities"), NAME, "completion_probabilities"
        )
        if not probabilities:
            raise reply_error(NAME, "completion_probabilities is empty")
        first = as_mapping(probabilities[0], NAME, "completion_probabilities[0]")
        entries = parse_alternatives(first)
        alternatives: dict[int, float] = {}
        for index, item in enumerate(entries):
            entry = as_mapping(item, NAME, f"top_logprobs[{index}]")
            alternatives[as_token_id(entry.get("id"), NAME)] = entry_logprob(entry)
        return PositionLogprobs(
            position=position,
            actual_logprob=alternatives.get(token_ids[position]),
            alternatives=alternatives,
            top_count=len(entries),
        )

    def score_prompt(
        self,
        token_ids: Sequence[int],
        positions: Sequence[int],
        k: int,
        named_ids: Sequence[Sequence[int]] | None = None,
    ) -> dict[int, PositionLogprobs]:
        self.check_k(k)
        return {position: self.score_position(token_ids, position, k) for position in positions}

    def server_version(self) -> str | None:
        return self.optional_version("/props", "build_info")

    def tokenize_text(self, text: str, add_special_tokens: bool) -> list[int]:
        body: JsonObject = {"content": text, "add_special": add_special_tokens}
        return token_list(self.connection.post_json("/tokenize", body), NAME)
