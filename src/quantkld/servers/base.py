import math
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar
from urllib.parse import urlsplit

import httpx

from quantkld.errors import ServerUnsupportedError, UsageError
from quantkld.jsonfields import JsonObject

LOGPROB_UPPER_TOLERANCE = 1e-4
ERROR_SNIPPET_CHARS = 200


class Mode(StrEnum):
    PROMPT = "prompt"
    PER_POSITION = "per_position"


@dataclass(frozen=True)
class Capabilities:
    name: str
    mode: Mode
    max_k: int | None
    named_ids: bool
    token_id_prompts: bool
    tokenize_endpoint: str | None
    version_source: str
    experimental: bool = False

    def to_json(self) -> JsonObject:
        return {
            "name": self.name,
            "modes": [self.mode.value],
            "max_k": self.max_k,
            "named_ids": self.named_ids,
            "token_id_prompts": self.token_id_prompts,
            "tokenize_endpoint": self.tokenize_endpoint,
            "version_source": self.version_source,
            "experimental": self.experimental,
        }


@dataclass(frozen=True)
class PositionLogprobs:
    position: int
    actual_logprob: float | None
    alternatives: dict[int, float]
    top_count: int


def server_root(base_url: str) -> str:
    parts = urlsplit(base_url)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise UsageError("--base-url must be an http or https URL")
    if parts.query or parts.fragment:
        raise UsageError("--base-url must not contain a query or fragment")
    path = parts.path.rstrip("/")
    if path.endswith("/v1"):
        path = path[: -len("/v1")]
    return f"{parts.scheme}://{parts.netloc}{path}"


class ServerConnection:
    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout: float = 120.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self.client = httpx.Client(
            base_url=server_root(base_url),
            headers=headers,
            timeout=timeout,
            transport=transport,
            follow_redirects=False,
            trust_env=False,
        )

    def close(self) -> None:
        self.client.close()

    def request_json(self, method: str, path: str, body: JsonObject | None = None) -> Any:
        try:
            response = self.client.request(method, path, json=body)
        except httpx.TimeoutException as error:
            raise ServerUnsupportedError(f"request to {path} timed out") from error
        except httpx.HTTPError as error:
            raise ServerUnsupportedError(
                f"server unreachable on {path}: {type(error).__name__}"
            ) from error
        if response.status_code >= 400:
            snippet = response.text[:ERROR_SNIPPET_CHARS].strip()
            raise ServerUnsupportedError(f"{path} returned HTTP {response.status_code}: {snippet}")
        try:
            return response.json()
        except ValueError as error:
            raise ServerUnsupportedError(f"{path} did not return JSON") from error

    def post_json(self, path: str, body: JsonObject) -> Any:
        return self.request_json("POST", path, body)

    def get_json(self, path: str) -> Any:
        return self.request_json("GET", path)


def reply_error(server: str, problem: str) -> ServerUnsupportedError:
    return ServerUnsupportedError(f"{server} reply: {problem}")


def as_logprob(value: object, server: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise reply_error(server, f"logprob {value!r} is not a number")
    number = float(value)
    if not math.isfinite(number) or number > LOGPROB_UPPER_TOLERANCE:
        raise reply_error(server, f"logprob {value!r} is not a finite value at or below 0")
    return number


def as_token_id(value: object, server: str) -> int:
    if isinstance(value, bool):
        raise reply_error(server, f"token id {value!r} is not an integer")
    if isinstance(value, int):
        token_id = value
    elif isinstance(value, str):
        text = value.removeprefix("token_id:")
        if not text.isdigit():
            raise reply_error(server, f"key {value!r} is a decoded string, not a token id")
        token_id = int(text)
    else:
        raise reply_error(server, f"token id {value!r} is not an integer")
    if token_id < 0:
        raise reply_error(server, f"token id {token_id} is negative")
    return token_id


def as_mapping(value: object, server: str, what: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise reply_error(server, f"{what} is not an object")
    return value


def as_list(value: object, server: str, what: str) -> list[Any]:
    if not isinstance(value, list):
        raise reply_error(server, f"{what} is not a list")
    return value


def token_list(reply: object, server: str) -> list[int]:
    tokens = as_list(as_mapping(reply, server, "tokenize reply").get("tokens"), server, "tokens")
    return [as_token_id(token, server) for token in tokens]


class ServerAdapter(ABC):
    capabilities: ClassVar[Capabilities]

    def __init__(self, connection: ServerConnection, model: str) -> None:
        self.connection = connection
        self.model = model

    @property
    def name(self) -> str:
        return self.capabilities.name

    @abstractmethod
    def score_prompt(
        self,
        token_ids: Sequence[int],
        positions: Sequence[int],
        k: int,
        named_ids: Sequence[Sequence[int]] | None = None,
    ) -> dict[int, PositionLogprobs]: ...

    @abstractmethod
    def server_version(self) -> str | None: ...

    @abstractmethod
    def request_settings(self, k: int) -> JsonObject: ...

    def tokenize_text(self, text: str, add_special_tokens: bool) -> list[int]:
        raise ServerUnsupportedError(f"{self.name} has no tokenize endpoint")

    def tokenize_chat(
        self,
        messages: Sequence[JsonObject],
        tools: Sequence[JsonObject],
        add_generation_prompt: bool,
        continue_final_message: bool,
    ) -> list[int]:
        raise ServerUnsupportedError(f"{self.name} cannot apply a chat template for tokenisation")

    def check_k(self, k: int) -> None:
        if k < 1:
            raise UsageError("k must be at least 1")
        if self.capabilities.max_k is not None and k > self.capabilities.max_k:
            raise ServerUnsupportedError(
                f"{self.name} returns at most {self.capabilities.max_k} alternatives per position"
            )

    def optional_version(self, path: str, key: str) -> str | None:
        try:
            reply = self.connection.get_json(path)
        except ServerUnsupportedError:
            return None
        if isinstance(reply, Mapping):
            value = reply.get(key)
            if isinstance(value, str | int | float) and not isinstance(value, bool):
                return str(value)
        return None
