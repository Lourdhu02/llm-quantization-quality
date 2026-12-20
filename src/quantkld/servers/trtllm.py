from collections.abc import Sequence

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
)

NAME = "trtllm"
MAX_TOP_LOGPROBS = 100


class TrtllmAdapter(ServerAdapter):
    capabilities = Capabilities(
        name=NAME,
        mode=Mode.PROMPT,
        max_k=MAX_TOP_LOGPROBS,
        named_ids=False,
        token_id_prompts=True,
        tokenize_endpoint=None,
        version_source="/version",
    )

    def request_settings(self, k: int) -> JsonObject:
        return {
            "endpoint": "/v1/completions",
            "temperature": 0.0,
            "max_tokens": 1,
            "echo": True,
            "logprobs": k,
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
            "echo": True,
            "logprobs": k,
            "return_tokens_as_token_ids": True,
        }
        reply = as_mapping(self.connection.post_json("/v1/completions", body), NAME, "reply")
        choices = as_list(reply.get("choices"), NAME, "choices")
        if not choices:
            raise reply_error(NAME, "no choices returned")
        logprobs = as_mapping(
            as_mapping(choices[0], NAME, "choice").get("logprobs"),
            NAME,
            "logprobs; echo logprobs need the PyTorch backend",
        )
        tokens = as_list(logprobs.get("tokens"), NAME, "tokens")
        token_logprobs = as_list(logprobs.get("token_logprobs"), NAME, "token_logprobs")
        top_logprobs = as_list(logprobs.get("top_logprobs"), NAME, "top_logprobs")
        if len(token_logprobs) < len(token_ids) or len(top_logprobs) < len(token_ids):
            raise reply_error(NAME, "echoed logprobs do not cover the prompt")
        result: dict[int, PositionLogprobs] = {}
        for position in positions:
            if (
                position < len(tokens)
                and as_token_id(tokens[position], NAME) != token_ids[position]
            ):
                raise reply_error(NAME, f"position {position} echoes a different token")
            entry = top_logprobs[position]
            if entry is None:
                continue
            alternatives = {
                as_token_id(key, NAME): as_logprob(value, NAME)
                for key, value in as_mapping(entry, NAME, f"top_logprobs[{position}]").items()
            }
            actual_value = token_logprobs[position]
            actual_logprob = None if actual_value is None else as_logprob(actual_value, NAME)
            if actual_logprob is not None:
                alternatives.setdefault(token_ids[position], actual_logprob)
            result[position] = PositionLogprobs(
                position=position,
                actual_logprob=actual_logprob,
                alternatives=alternatives,
                top_count=len(entry),
            )
        return result

    def server_version(self) -> str | None:
        return self.optional_version("/version", "version")
