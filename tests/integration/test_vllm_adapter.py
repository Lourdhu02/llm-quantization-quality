import httpx
import pytest

from quantkld.errors import ServerUnsupportedError, UsageError
from quantkld.servers import Mode, ServerAdapter, create_adapter, server_root
from tests.fake_servers import BASE_URL, FakeModel, FakeVllm, render_chat
from tests.synthetic import top_entries

PROMPT = [1, 40, 41, 42, 43, 44, 45]


def make(server: FakeVllm, api_key: str | None = None) -> ServerAdapter:
    return create_adapter("vllm", BASE_URL, "my-quant", api_key=api_key, transport=server.transport)


def test_sends_token_ids_and_prompt_logprobs() -> None:
    server = FakeVllm(FakeModel())
    make(server).score_prompt(PROMPT, [2, 3], k=5)
    method, path, body = server.requests[0]
    assert (method, path) == ("POST", "/v1/completions")
    assert body["prompt"] == PROMPT
    assert body["prompt_logprobs"] == 5
    assert body["temperature"] == 0.0
    assert "messages" not in body


def test_returns_alternatives_keyed_by_token_id() -> None:
    model = FakeModel()
    server = FakeVllm(model)
    replies = make(server).score_prompt(PROMPT, [3, 5], k=5)
    assert sorted(replies) == [3, 5]
    reply = replies[3]
    distribution = model.distribution(PROMPT[:3])
    for token_id, logprob in top_entries(distribution, 5):
        assert reply.alternatives[token_id] == logprob
    assert reply.actual_logprob == distribution[PROMPT[3]]
    assert reply.top_count == 5


def test_actual_token_outside_top_k_is_not_counted_as_top() -> None:
    model = FakeModel()
    server = FakeVllm(model)
    reply = make(server).score_prompt(PROMPT, [4], k=1)[4]
    if model.rank_of(PROMPT[:4], PROMPT[4]) > 1:
        assert len(reply.alternatives) == 2
    assert reply.top_count == 1
    assert reply.actual_logprob == model.distribution(PROMPT[:4])[PROMPT[4]]


def test_too_many_alternatives_maps_to_server_unsupported() -> None:
    server = FakeVllm(FakeModel(), max_logprobs=20)
    with pytest.raises(ServerUnsupportedError, match="HTTP 400"):
        make(server).score_prompt(PROMPT, [2], k=64)


def test_missing_prompt_logprobs_is_reported() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"text": "x", "prompt_logprobs": None}]})

    adapter = create_adapter("vllm", BASE_URL, "m", transport=httpx.MockTransport(handler))
    with pytest.raises(ServerUnsupportedError, match="no prompt_logprobs"):
        adapter.score_prompt(PROMPT, [2], k=5)


def test_decoded_string_keys_are_rejected() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        entry = {"hello": {"logprob": -0.1, "rank": 1}}
        return httpx.Response(200, json={"choices": [{"prompt_logprobs": [None, entry, entry]}]})

    adapter = create_adapter("vllm", BASE_URL, "m", transport=httpx.MockTransport(handler))
    with pytest.raises(ServerUnsupportedError, match="decoded string"):
        adapter.score_prompt([1, 2, 3], [1], k=1)


def test_null_entries_become_missing_positions() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        entry = {"7": {"logprob": -0.5, "rank": 1}}
        return httpx.Response(200, json={"choices": [{"prompt_logprobs": [None, None, entry]}]})

    adapter = create_adapter("vllm", BASE_URL, "m", transport=httpx.MockTransport(handler))
    replies = adapter.score_prompt([1, 2, 7], [1, 2], k=1)
    assert list(replies) == [2]
    assert replies[2].actual_logprob == -0.5


def test_unreachable_server_message_has_no_host() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused to quant-host.invalid", request=request)

    adapter = create_adapter("vllm", BASE_URL, "m", transport=httpx.MockTransport(handler))
    with pytest.raises(ServerUnsupportedError) as raised:
        adapter.score_prompt(PROMPT, [2], k=5)
    assert "quant-host" not in str(raised.value)


def test_api_key_is_sent_as_bearer_header() -> None:
    server = FakeVllm(FakeModel())
    make(server, api_key="secret-value").score_prompt(PROMPT, [2], k=2)
    assert server.headers[0]["authorization"] == "Bearer secret-value"


def test_version_and_tokenize_endpoints() -> None:
    server = FakeVllm(FakeModel())
    adapter = make(server)
    assert adapter.server_version() == "0.35.0"
    assert adapter.tokenize_text("ab", add_special_tokens=True)[0] == 1
    messages = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "yo"}]
    ids = adapter.tokenize_chat(
        messages, [], add_generation_prompt=False, continue_final_message=True
    )
    assert ids == render_chat(messages, None, False, True)
    assert server.bodies("/tokenize")[1]["continue_final_message"] is True


def test_capabilities() -> None:
    adapter = make(FakeVllm(FakeModel()))
    assert adapter.capabilities.mode is Mode.PROMPT
    assert adapter.capabilities.token_id_prompts
    assert not adapter.capabilities.named_ids


@pytest.mark.parametrize(
    ("base_url", "root"),
    [
        ("http://localhost:8000/v1", "http://localhost:8000"),
        ("http://localhost:8000/v1/", "http://localhost:8000"),
        ("https://example.invalid/proxy/v1", "https://example.invalid/proxy"),
        ("http://localhost:8080", "http://localhost:8080"),
    ],
)
def test_server_root(base_url: str, root: str) -> None:
    assert server_root(base_url) == root


@pytest.mark.parametrize("base_url", ["localhost:8000", "ftp://x/v1", "http://x/v1?key=1"])
def test_server_root_rejects_bad_urls(base_url: str) -> None:
    with pytest.raises(UsageError):
        server_root(base_url)


def test_unknown_server_name() -> None:
    with pytest.raises(UsageError, match="unknown server"):
        create_adapter("ollama", BASE_URL, "m")
