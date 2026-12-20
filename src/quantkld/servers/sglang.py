from collections.abc import Sequence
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

NAME = "sglang"


def parse_entry(value: object, what: str) -> tuple[int, float | None]:
    entry = as_list(value, NAME, what)
    if len(entry) < 2:
        raise reply_error(NAME, f"{what} has fewer than two fields")
    logprob = None if entry[0] is None else as_logprob(entry[0], NAME)
    return as_token_id(entry[1], NAME), logprob


def parse_entries(value: object, what: str) -> dict[int, float]:
    if value is None:
        return {}
    parsed: dict[int, float] = {}
    for index, item in enumerate(as_list(value, NAME, what)):
        token_id, logprob = parse_entry(item, f"{what}[{index}]")
        if logprob is not None:
            parsed[token_id] = logprob
    return parsed


def row_at(rows: list[Any] | None, position: int) -> object:
    if rows is None or position >= len(rows):
        return None
    return rows[position]


class SglangAdapter(ServerAdapter):
    capabilities = Capabilities(
        name=NAME,
        mode=Mode.PROMPT,
        max_k=None,
        named_ids=True,
        token_id_prompts=True,
        tokenize_endpoint="/tokenize",
        version_source="/get_server_info",
    )

    def request_settings(self, k: int) -> JsonObject:
        return {
            "endpoint": "/generate",
            "temperature": 0.0,
            "max_new_tokens": 0,
            "logprob_start_len": 0,
            "top_logprobs_num": k,
        }

    def build_body(
        self,
        token_ids: Sequence[int],
        positions: Sequence[int],
        k: int,
        named_ids: Sequence[Sequence[int]] | None,
    ) -> JsonObject:
        body: JsonObject = {
            "input_ids": list(token_ids),
            "sampling_params": {"max_new_tokens": 0, "temperature": 0.0},
            "return_logprob": True,
            "logprob_start_len": 0,
            "top_logprobs_num": k,
            "return_text_in_logprobs": False,
        }
        if named_ids is not None:
            rows: list[list[int]] = [[] for _ in token_ids]
            for position, ids in zip(positions, named_ids, strict=True):
                rows[position] = list(ids)
            body["token_ids_logprob_rows"] = rows
        return body

    def score_prompt(
        self,
        token_ids: Sequence[int],
        positions: Sequence[int],
        k: int,
        named_ids: Sequence[Sequence[int]] | None = None,
    ) -> dict[int, PositionLogprobs]:
        self.check_k(k)
        body = self.build_body(token_ids, positions, k, named_ids)
        reply = self.connection.post_json("/generate", body)
        if isinstance(reply, list) and len(reply) == 1:
            reply = reply[0]
        meta = as_mapping(as_mapping(reply, NAME, "reply").get("meta_info"), NAME, "meta_info")
        actual_rows = as_list(meta.get("input_token_logprobs"), NAME, "input_token_logprobs")
        top_rows = as_list(meta.get("input_top_logprobs"), NAME, "input_top_logprobs")
        named_value = meta.get("input_token_ids_logprobs")
        named_rows = None if named_value is None else as_list(named_value, NAME, "named rows")
        if named_ids is not None and named_rows is None:
            raise reply_error(NAME, "named-id logprobs were requested but not returned")
        result: dict[int, PositionLogprobs] = {}
        for position in positions:
            actual_row = row_at(actual_rows, position)
            if actual_row is None:
                continue
            actual_id, actual_logprob = parse_entry(actual_row, f"input_token_logprobs[{position}]")
            if actual_id != token_ids[position]:
                raise reply_error(NAME, f"position {position} reports a different input token")
            top = parse_entries(row_at(top_rows, position), f"input_top_logprobs[{position}]")
            named = parse_entries(row_at(named_rows, position), f"named rows[{position}]")
            alternatives = {**named, **top}
            if actual_logprob is not None:
                alternatives[actual_id] = actual_logprob
            result[position] = PositionLogprobs(
                position=position,
                actual_logprob=actual_logprob,
                alternatives=alternatives,
                top_count=len(top),
            )
        return result

    def server_version(self) -> str | None:
        return self.optional_version("/get_server_info", "version")

    def tokenize_text(self, text: str, add_special_tokens: bool) -> list[int]:
        body: JsonObject = {
            "model": self.model,
            "prompt": text,
            "add_special_tokens": add_special_tokens,
        }
        return token_list(self.connection.post_json("/tokenize", body), NAME)
