import pytest

from quantkld.errors import ServerUnsupportedError
from quantkld.servers import ServerAdapter, create_adapter
from tests.fake_servers import BASE_URL, FakeModel, FakeTrtllm
from tests.synthetic import top_entries

PROMPT = [1, 60, 61, 62, 63]


def make(server: FakeTrtllm) -> ServerAdapter:
    return create_adapter("trtllm", BASE_URL, "my-quant", transport=server.transport)


def test_request_uses_echo_with_token_ids() -> None:
    server = FakeTrtllm(FakeModel())
    make(server).score_prompt(PROMPT, [2], k=4)
    method, path, body = server.requests[0]
    assert (method, path) == ("POST", "/v1/completions")
    assert body["prompt"] == PROMPT
    assert body["echo"] is True
    assert body["logprobs"] == 4
    assert body["return_tokens_as_token_ids"] is True


def test_parses_echoed_prompt_logprobs() -> None:
    model = FakeModel()
    replies = make(FakeTrtllm(model)).score_prompt(PROMPT, [1, 3], k=4)
    distribution = model.distribution(PROMPT[:3])
    assert dict(top_entries(distribution, 4)).items() <= replies[3].alternatives.items()
    assert replies[3].actual_logprob == distribution[PROMPT[3]]
    assert replies[3].top_count == 4
    assert 1 in replies


def test_rejects_decoded_string_keys() -> None:
    with pytest.raises(ServerUnsupportedError, match="decoded string"):
        make(FakeTrtllm(FakeModel(), string_keys=True)).score_prompt(PROMPT, [2], k=2)


def test_rejects_k_above_the_server_limit() -> None:
    server = FakeTrtllm(FakeModel())
    with pytest.raises(ServerUnsupportedError, match="at most 100"):
        make(server).score_prompt(PROMPT, [2], k=101)
    assert server.requests == []


def test_has_no_tokenize_endpoint() -> None:
    adapter = make(FakeTrtllm(FakeModel()))
    assert adapter.server_version() == "1.3.0"
    with pytest.raises(ServerUnsupportedError, match="no tokenize endpoint"):
        adapter.tokenize_text("x", add_special_tokens=False)
