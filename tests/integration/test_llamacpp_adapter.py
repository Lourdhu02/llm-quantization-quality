import pytest

from quantkld.servers import Mode, ServerAdapter, create_adapter
from tests.fake_servers import BASE_URL, FakeLlamacpp, FakeModel
from tests.synthetic import top_entries

PROMPT = [1, 70, 71, 72, 73]


def make(server: FakeLlamacpp) -> ServerAdapter:
    return create_adapter("llamacpp", BASE_URL, "my-quant", transport=server.transport)


def test_sends_one_request_per_position_with_the_prefix() -> None:
    server = FakeLlamacpp(FakeModel())
    make(server).score_prompt(PROMPT, [2, 4], k=3)
    bodies = server.bodies("/completion")
    assert [body["prompt"] for body in bodies] == [PROMPT[:2], PROMPT[:4]]
    for body in bodies:
        assert body["n_predict"] == 1
        assert body["n_probs"] == 3
        assert body["cache_prompt"] is True
        assert body["temperature"] < 0


@pytest.mark.parametrize("use_probabilities", [False, True])
def test_reads_the_distribution_of_the_next_token(use_probabilities: bool) -> None:
    model = FakeModel()
    server = FakeLlamacpp(model, use_probabilities=use_probabilities)
    replies = make(server).score_prompt(PROMPT, [3], k=200)
    distribution = model.distribution(PROMPT[:3])
    for token_id, logprob in top_entries(distribution, 5):
        assert replies[3].alternatives[token_id] == pytest.approx(logprob, abs=1e-12, rel=1e-12)
    assert replies[3].actual_logprob == pytest.approx(distribution[PROMPT[3]], abs=1e-12)
    assert replies[3].top_count == 200


def test_actual_token_outside_top_k_is_missing() -> None:
    model = FakeModel()
    replies = make(FakeLlamacpp(model)).score_prompt(PROMPT, [2], k=1)
    if model.rank_of(PROMPT[:2], PROMPT[2]) > 1:
        assert replies[2].actual_logprob is None


def test_is_experimental_per_position_mode() -> None:
    adapter = make(FakeLlamacpp(FakeModel()))
    assert adapter.capabilities.mode is Mode.PER_POSITION
    assert adapter.capabilities.experimental
    assert adapter.server_version() == "b7000-synthetic"
    assert adapter.tokenize_text("a", add_special_tokens=True)[0] == 1
