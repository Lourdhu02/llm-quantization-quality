import hashlib
import json
import math
import random
from collections.abc import Callable, Sequence
from typing import Any

import httpx

from tests.synthetic import VOCAB_SIZE, perturb, random_distribution, top_entries

BOS_ID = 1
END_ID = 2
ROLE_IDS = {"system": 180, "user": 181, "assistant": 182, "tool": 183}
TOOLS_ID = 184
TEXT_ID_OFFSET = 3
TEXT_ID_RANGE = 170
BASE_URL = "http://quant-host.invalid:8000/v1"


def prefix_seed(prefix: Sequence[int]) -> int:
    digest = hashlib.sha256(",".join(str(token) for token in prefix).encode()).digest()
    return int.from_bytes(digest[:8], "big")


class FakeModel:
    def __init__(self, noise: float = 0.0, vocab_size: int = VOCAB_SIZE) -> None:
        self.noise = noise
        self.vocab_size = vocab_size
        self.cache: dict[tuple[int, ...], list[float]] = {}

    def distribution(self, prefix: Sequence[int]) -> list[float]:
        key = tuple(prefix)
        if key not in self.cache:
            seed = prefix_seed(key)
            base = random_distribution(random.Random(seed), self.vocab_size)
            if self.noise > 0:
                base = perturb(random.Random(seed ^ 0x5EED), base, self.noise)
            self.cache[key] = base
        return self.cache[key]

    def rank_of(self, prefix: Sequence[int], token_id: int) -> int:
        distribution = self.distribution(prefix)
        ranked = top_entries(distribution, len(distribution))
        return 1 + [index for index, _ in ranked].index(token_id)


def text_ids(text: str) -> list[int]:
    return [TEXT_ID_OFFSET + byte % TEXT_ID_RANGE for byte in text.encode("utf-8")]


def tokenize_text(text: str, add_special_tokens: bool) -> list[int]:
    return ([BOS_ID] if add_special_tokens else []) + text_ids(text)


def render_chat(
    messages: Sequence[dict[str, Any]],
    tools: Sequence[dict[str, Any]] | None,
    add_generation_prompt: bool,
    continue_final_message: bool,
) -> list[int]:
    ids = [BOS_ID]
    if tools:
        ids += [TOOLS_ID, *text_ids(json.dumps(tools, sort_keys=True))]
    for index, message in enumerate(messages):
        ids += [ROLE_IDS[message["role"]], *text_ids(message["content"])]
        if not (continue_final_message and index == len(messages) - 1):
            ids.append(END_ID)
    if add_generation_prompt:
        ids.append(ROLE_IDS["assistant"])
    return ids


def json_response(payload: Any, status_code: int = 200) -> httpx.Response:
    return httpx.Response(status_code, json=payload)


Route = Callable[[dict[str, Any]], httpx.Response]


class FakeServer:
    def __init__(self, model: FakeModel) -> None:
        self.model = model
        self.requests: list[tuple[str, str, dict[str, Any]]] = []
        self.headers: list[httpx.Headers] = []
        self.routes: dict[tuple[str, str], Route] = {}

    def handler(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else {}
        self.requests.append((request.method, request.url.path, body))
        self.headers.append(request.headers)
        route = self.routes.get((request.method, request.url.path))
        if route is None:
            return json_response({"error": "not found"}, 404)
        return route(body)

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handler)

    def bodies(self, path: str) -> list[dict[str, Any]]:
        return [body for _, request_path, body in self.requests if request_path == path]


class FakeVllm(FakeServer):
    def __init__(self, model: FakeModel, max_logprobs: int = 20) -> None:
        super().__init__(model)
        self.max_logprobs = max_logprobs
        self.routes = {
            ("POST", "/v1/completions"): self.completions,
            ("GET", "/version"): lambda _: json_response({"version": "0.35.0"}),
            ("POST", "/tokenize"): self.tokenize,
        }

    def prompt_entry(self, prompt: list[int], position: int, k: int) -> dict[str, Any]:
        distribution = self.model.distribution(prompt[:position])
        entry = {
            str(token_id): {"logprob": logprob, "rank": rank, "decoded_token": f"t{token_id}"}
            for rank, (token_id, logprob) in enumerate(top_entries(distribution, k), start=1)
        }
        actual = prompt[position]
        entry.setdefault(
            str(actual),
            {
                "logprob": distribution[actual],
                "rank": self.model.rank_of(prompt[:position], actual),
                "decoded_token": f"t{actual}",
            },
        )
        return entry

    def completions(self, body: dict[str, Any]) -> httpx.Response:
        k = body.get("prompt_logprobs")
        if k is not None and k > self.max_logprobs:
            return json_response(
                {
                    "error": {
                        "message": f"Requested prompt logprobs of {k}, which is greater "
                        f"than max allowed: {self.max_logprobs}",
                        "code": 400,
                    }
                },
                400,
            )
        prompt = body["prompt"]
        prompt_logprobs: list[Any] | None = None
        if k is not None:
            prompt_logprobs = [None]
            prompt_logprobs += [self.prompt_entry(prompt, i, k) for i in range(1, len(prompt))]
        return json_response(
            {
                "id": "cmpl-synthetic",
                "object": "text_completion",
                "model": body["model"],
                "choices": [
                    {
                        "index": 0,
                        "text": "t0",
                        "logprobs": None,
                        "finish_reason": "length",
                        "prompt_logprobs": prompt_logprobs,
                    }
                ],
                "usage": {"prompt_tokens": len(prompt), "completion_tokens": 1},
            }
        )

    def tokenize(self, body: dict[str, Any]) -> httpx.Response:
        if "messages" in body:
            tokens = render_chat(
                body["messages"],
                body.get("tools"),
                body.get("add_generation_prompt", True),
                body.get("continue_final_message", False),
            )
        elif "prompt" in body:
            tokens = tokenize_text(body["prompt"], body.get("add_special_tokens", True))
        else:
            return json_response({"error": {"message": "Field required: prompt"}}, 400)
        return json_response({"count": len(tokens), "max_model_len": 8192, "tokens": tokens})


class FakeSglang(FakeServer):
    def __init__(self, model: FakeModel, return_named_rows: bool = True) -> None:
        super().__init__(model)
        self.return_named_rows = return_named_rows
        self.routes = {
            ("POST", "/generate"): self.generate,
            ("GET", "/get_server_info"): lambda _: json_response({"version": "1.0.0"}),
            ("POST", "/tokenize"): self.tokenize,
        }

    def generate(self, body: dict[str, Any]) -> httpx.Response:
        ids = body["input_ids"]
        k = body["top_logprobs_num"]
        rows = body.get("token_ids_logprob_rows")
        token_logprobs: list[Any] = [[None, ids[0], None]]
        top_logprobs: list[Any] = [None]
        named_logprobs: list[Any] = [None]
        for position in range(1, len(ids)):
            distribution = self.model.distribution(ids[:position])
            token_logprobs.append([distribution[ids[position]], ids[position], None])
            top_logprobs.append(
                [[logprob, token_id, None] for token_id, logprob in top_entries(distribution, k)]
            )
            row = rows[position] if rows else []
            named_logprobs.append(
                [[distribution[token_id], token_id, None] for token_id in row] or None
            )
        meta: dict[str, Any] = {
            "id": "synthetic",
            "prompt_tokens": len(ids),
            "completion_tokens": 0,
            "input_token_logprobs": token_logprobs,
            "input_top_logprobs": top_logprobs,
        }
        if rows is not None and self.return_named_rows:
            meta["input_token_ids_logprobs"] = named_logprobs
        return json_response({"text": "", "meta_info": meta})

    def tokenize(self, body: dict[str, Any]) -> httpx.Response:
        tokens = tokenize_text(body["prompt"], body.get("add_special_tokens", True))
        return json_response({"tokens": tokens, "count": len(tokens), "max_model_len": 8192})


class FakeTrtllm(FakeServer):
    def __init__(self, model: FakeModel, string_keys: bool = False) -> None:
        super().__init__(model)
        self.string_keys = string_keys
        self.routes = {
            ("POST", "/v1/completions"): self.completions,
            ("GET", "/version"): lambda _: json_response({"version": "1.3.0"}),
        }

    def key(self, token_id: int) -> str:
        return f"t{token_id}" if self.string_keys else f"token_id:{token_id}"

    def completions(self, body: dict[str, Any]) -> httpx.Response:
        prompt = body["prompt"]
        k = body["logprobs"]
        tokens = [self.key(token_id) for token_id in prompt]
        token_logprobs: list[Any] = [None]
        top_logprobs: list[Any] = [None]
        for position in range(1, len(prompt)):
            distribution = self.model.distribution(prompt[:position])
            token_logprobs.append(distribution[prompt[position]])
            top_logprobs.append(
                {self.key(token_id): logprob for token_id, logprob in top_entries(distribution, k)}
            )
        final = self.model.distribution(prompt)
        generated, generated_logprob = top_entries(final, 1)[0]
        tokens.append(self.key(generated))
        token_logprobs.append(generated_logprob)
        top_logprobs.append({self.key(generated): generated_logprob})
        return json_response(
            {
                "id": "cmpl-synthetic",
                "object": "text_completion",
                "choices": [
                    {
                        "index": 0,
                        "text": "",
                        "logprobs": {
                            "tokens": tokens,
                            "token_logprobs": token_logprobs,
                            "top_logprobs": top_logprobs,
                            "text_offset": list(range(len(tokens))),
                        },
                        "finish_reason": "length",
                    }
                ],
            }
        )


class FakeLlamacpp(FakeServer):
    def __init__(self, model: FakeModel, use_probabilities: bool = False) -> None:
        super().__init__(model)
        self.use_probabilities = use_probabilities
        self.routes = {
            ("POST", "/completion"): self.completion,
            ("GET", "/props"): lambda _: json_response({"build_info": "b7000-synthetic"}),
            ("POST", "/tokenize"): self.tokenize,
        }

    def alternative(self, token_id: int, logprob: float) -> dict[str, Any]:
        entry: dict[str, Any] = {"id": token_id, "token": f"t{token_id}", "bytes": [116]}
        if self.use_probabilities:
            entry["prob"] = math.exp(logprob)
        else:
            entry["logprob"] = logprob
        return entry

    def completion(self, body: dict[str, Any]) -> httpx.Response:
        distribution = self.model.distribution(body["prompt"])
        top = top_entries(distribution, body["n_probs"])
        first = self.alternative(*top[0])
        key = "top_probs" if self.use_probabilities else "top_logprobs"
        first[key] = [self.alternative(token_id, logprob) for token_id, logprob in top]
        return json_response(
            {
                "content": first["token"],
                "tokens": [],
                "stop": True,
                "completion_probabilities": [first],
            }
        )

    def tokenize(self, body: dict[str, Any]) -> httpx.Response:
        return json_response({"tokens": tokenize_text(body["content"], body["add_special"])})
