import httpx
import pytest

from quantkld.errors import ServerUnsupportedError
from quantkld.servers import ServerAdapter, create_adapter
from tests.fake_servers import BASE_URL, FakeModel, FakeSglang, tokenize_text
from tests.synthetic import top_entries

PROMPT = [1, 50, 51, 52, 53, 54]


def make(server: FakeSglang) -> ServerAdapter:
    return create_adapter("sglang", BASE_URL, "my-quant", transport=server.transport)


def test_request_uses_native_generate_with_token_ids() -> None:
    server = FakeSglang(FakeModel())
    make(server).score_prompt(PROMPT, [2, 4], k=3)
    method, path, body = server.requests[0]
    assert (method, path) == ("POST", "/generate")
    assert body["input_ids"] == PROMPT
    assert body["logprob_start_len"] == 0
    assert body["sampling_params"]["max_new_tokens"] == 0
    assert body["top_logprobs_num"] == 3
    assert "token_ids_logprob_rows" not in body


def test_named_ids_are_sent_per_position_and_returned() -> None:
    model = FakeModel()
    server = FakeSglang(model)
    named = [[7, 8, 9], [10, 11]]
    replies = make(server).score_prompt(PROMPT, [2, 4], k=2, named_ids=named)
    rows = server.bodies("/generate")[0]["token_ids_logprob_rows"]
    assert len(rows) == len(PROMPT)
    assert rows[2] == [7, 8, 9]
    assert rows[4] == [10, 11]
    assert rows[3] == []
    distribution = model.distribution(PROMPT[:2])
    for token_id in (7, 8, 9):
        assert replies[2].alternatives[token_id] == distribution[token_id]
    for token_id, logprob in top_entries(distribution, 2):
        assert replies[2].alternatives[token_id] == logprob
    assert replies[2].top_count == 2
    assert replies[2].actual_logprob == distribution[PROMPT[2]]


def test_missing_named_rows_is_an_error() -> None:
    server = FakeSglang(FakeModel(), return_named_rows=False)
    with pytest.raises(ServerUnsupportedError, match="named-id"):
        make(server).score_prompt(PROMPT, [2], k=2, named_ids=[[1]])


def test_wrong_input_token_is_an_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        meta = {
            "input_token_logprobs": [[None, 1, None], [-0.1, 99, None]],
            "input_top_logprobs": [None, [[-0.1, 99, None]]],
        }
        return httpx.Response(200, json={"text": "", "meta_info": meta})

    adapter = create_adapter("sglang", BASE_URL, "m", transport=httpx.MockTransport(handler))
    with pytest.raises(ServerUnsupportedError, match="different input token"):
        adapter.score_prompt([1, 2], [1], k=1)


def test_missing_meta_info_is_an_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"text": ""})

    adapter = create_adapter("sglang", BASE_URL, "m", transport=httpx.MockTransport(handler))
    with pytest.raises(ServerUnsupportedError, match="meta_info"):
        adapter.score_prompt([1, 2], [1], k=1)


def test_version_and_tokenize() -> None:
    adapter = make(FakeSglang(FakeModel()))
    assert adapter.server_version() == "1.0.0"
    assert adapter.tokenize_text("hi", add_special_tokens=False) == tokenize_text("hi", False)
    assert adapter.capabilities.named_ids
