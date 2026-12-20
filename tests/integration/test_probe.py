import httpx

from quantkld.servers import ServerAdapter, create_adapter, probe_server, suggest_server
from tests.fake_servers import (
    BASE_URL,
    FakeLlamacpp,
    FakeModel,
    FakeServer,
    FakeSglang,
    FakeTrtllm,
    FakeVllm,
)


def adapter_for(name: str, server: FakeServer) -> ServerAdapter:
    return create_adapter(name, BASE_URL, "my-quant", transport=server.transport)


def test_vllm_with_default_limit_is_usable_at_20() -> None:
    report = probe_server(adapter_for("vllm", FakeVllm(FakeModel())), k=20)
    assert report.usable
    assert report.prompt_logprobs
    assert report.returned_k == 20
    assert report.version == "0.35.0"
    assert report.tokenize_endpoint
    assert report.named_ids is None
    assert report.problems == ()


def test_vllm_refusing_large_k_is_reported() -> None:
    report = probe_server(adapter_for("vllm", FakeVllm(FakeModel(), max_logprobs=20)), k=64)
    assert not report.usable
    assert any("HTTP 400" in problem for problem in report.problems)


def test_sglang_named_ids_are_checked() -> None:
    report = probe_server(adapter_for("sglang", FakeSglang(FakeModel())))
    assert report.usable
    assert report.named_ids is True


def test_trtllm_without_tokenizer_falls_back_to_fixed_ids() -> None:
    server = FakeTrtllm(FakeModel())
    report = probe_server(adapter_for("trtllm", server))
    assert report.usable
    assert not report.tokenize_endpoint
    assert server.bodies("/v1/completions")[0]["prompt"] == [1, 2, 3, 4, 5, 6, 7, 8]


def test_llamacpp_is_usable_but_experimental() -> None:
    report = probe_server(adapter_for("llamacpp", FakeLlamacpp(FakeModel())))
    assert report.usable
    assert report.experimental
    assert report.to_json()["mode"] == "per_position"


def test_suggestion_prefers_stable_adapters() -> None:
    llamacpp = probe_server(adapter_for("llamacpp", FakeLlamacpp(FakeModel())))
    vllm = probe_server(adapter_for("vllm", FakeVllm(FakeModel())))
    assert suggest_server([llamacpp, vllm]) == "vllm"
    assert suggest_server([llamacpp]) == "llamacpp"


def test_unreachable_server_is_not_usable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    adapter = create_adapter("vllm", BASE_URL, "m", transport=httpx.MockTransport(handler))
    report = probe_server(adapter)
    assert not report.usable
    assert report.version is None
    assert suggest_server([report]) is None
