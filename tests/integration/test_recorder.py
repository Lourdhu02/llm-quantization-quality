import json
from pathlib import Path

import pytest

from quantkld.checksums import sha256_bytes
from quantkld.errors import InvalidRunError, ServerUnsupportedError, UsageError
from quantkld.fingerprint import ModelInfo, read_fingerprint
from quantkld.promptset import load_prompt_set
from quantkld.recorder import (
    RecordRequest,
    measure_noise_floor,
    record_fingerprint,
    tokenise_prompt,
    write_with_noise_floor,
)
from quantkld.servers import ServerAdapter, create_adapter
from tests.fake_servers import (
    BASE_URL,
    BOS_ID,
    ROLE_IDS,
    FakeModel,
    FakeServer,
    FakeSglang,
    FakeTrtllm,
    FakeVllm,
    text_ids,
)

EXAMPLE_SET = Path(__file__).resolve().parents[2] / "prompts" / "example-1"


def adapter_for(name: str, server: FakeServer) -> ServerAdapter:
    return create_adapter(name, BASE_URL, "reference-model", transport=server.transport)


def request(k_ref: int = 64) -> RecordRequest:
    return RecordRequest(
        fingerprint_id="synthetic@example-1",
        model=ModelInfo(
            id="example/synthetic", revision="1" * 40, precision="BF16", licence="Apache-2.0"
        ),
        tokenizer_sha256=sha256_bytes(b"tokenizer files"),
        chat_template_sha256=sha256_bytes(b"template"),
        created="2026-12-20",
        k_ref=k_ref,
        batch_invariant=True,
        hardware="synthetic",
        server_settings={"max_model_len": "8192"},
    )


def test_text_prompt_mask_skips_the_special_prefix() -> None:
    adapter = adapter_for("vllm", FakeVllm(FakeModel()))
    prompt = load_prompt_set(EXAMPLE_SET).prompts[0]
    tokenised = tokenise_prompt(adapter, prompt)
    assert tokenised.token_ids[0] == BOS_ID
    assert tokenised.score_mask[0] is False
    assert all(tokenised.score_mask[1:])


def test_chat_prompt_mask_covers_only_assistant_content() -> None:
    adapter = adapter_for("vllm", FakeVllm(FakeModel()))
    prompt = load_prompt_set(EXAMPLE_SET).prompts[1]
    tokenised = tokenise_prompt(adapter, prompt)
    scored = [tokenised.token_ids[index] for index in tokenised.scored_positions]
    assistant_text = "".join(
        message["content"] for message in prompt.messages if message["role"] == "assistant"
    )
    assert scored == text_ids(assistant_text)
    for index in tokenised.scored_positions:
        assert tokenised.token_ids[index - 1] != ROLE_IDS["user"]


def test_records_a_readable_fingerprint(tmp_path: Path) -> None:
    model = FakeModel()
    adapter = adapter_for("vllm", FakeVllm(model, max_logprobs=100))
    prompt_set = load_prompt_set(EXAMPLE_SET)
    messages: list[str] = []
    manifest, digest = record_fingerprint(
        adapter, prompt_set, request(), tmp_path / "fp", progress=messages.append
    )
    fingerprint = read_fingerprint(tmp_path / "fp", expected_manifest_sha256=digest)
    assert fingerprint.manifest == manifest
    assert manifest.prompt_set.full_name == "example-1"
    assert manifest.prompt_set.sha256 == prompt_set.sha256
    assert manifest.server.version == "0.35.0"
    assert manifest.sampling["prompt_logprobs"] == 64
    assert manifest.tokenizer.probe_ids == tuple(text_ids(manifest.tokenizer.probe_text))
    assert messages[-1] == "recorded 4/4 prompts"
    record = fingerprint.records[0]
    scored = record.positions[3]
    distribution = model.distribution(record.token_ids[: scored.position])
    assert scored.actual_logprob == pytest.approx(
        distribution[scored.actual_id], abs=1e-6, rel=1e-6
    )
    assert scored.top_logprobs[0] == pytest.approx(max(distribution), abs=1e-6, rel=1e-6)
    text = (tmp_path / "fp" / "manifest.json").read_text(encoding="utf-8")
    assert "quant-host" not in text
    assert json.loads(text)["server"]["settings"] == {"max_model_len": "8192"}


def test_server_returning_too_few_alternatives_is_refused(tmp_path: Path) -> None:
    adapter = adapter_for("vllm", FakeVllm(FakeModel(), max_logprobs=20))
    with pytest.raises(ServerUnsupportedError, match="HTTP 400"):
        record_fingerprint(adapter, load_prompt_set(EXAMPLE_SET), request(), tmp_path / "fp")


def test_only_vllm_and_sglang_record_references(tmp_path: Path) -> None:
    adapter = adapter_for("trtllm", FakeTrtllm(FakeModel()))
    with pytest.raises(UsageError, match="vllm or sglang"):
        record_fingerprint(adapter, load_prompt_set(EXAMPLE_SET), request(), tmp_path / "fp")


def test_k_ref_below_64_is_refused(tmp_path: Path) -> None:
    adapter = adapter_for("vllm", FakeVllm(FakeModel(), max_logprobs=100))
    with pytest.raises(UsageError, match="at least 64"):
        record_fingerprint(adapter, load_prompt_set(EXAMPLE_SET), request(32), tmp_path / "fp")


def test_sglang_cannot_tokenise_chat_prompts(tmp_path: Path) -> None:
    adapter = adapter_for("sglang", FakeSglang(FakeModel()))
    with pytest.raises(ServerUnsupportedError, match="chat template"):
        record_fingerprint(adapter, load_prompt_set(EXAMPLE_SET), request(), tmp_path / "fp")


def test_noise_floor_is_written_into_a_new_fingerprint(tmp_path: Path) -> None:
    model = FakeModel()
    adapter = adapter_for("vllm", FakeVllm(model, max_logprobs=100))
    _, digest = record_fingerprint(
        adapter, load_prompt_set(EXAMPLE_SET), request(), tmp_path / "fp"
    )
    fingerprint = read_fingerprint(tmp_path / "fp")
    repeat = adapter_for("vllm", FakeVllm(model, max_logprobs=100))
    noise_floor, comparison = measure_noise_floor(repeat, fingerprint, k=20, measured="2026-12-21")
    assert noise_floor.mean_kld == pytest.approx(0.0, abs=1e-6)
    assert noise_floor.ci_low <= noise_floor.ci_high
    assert comparison.overall.top1_agreement == 1.0
    manifest, new_digest = write_with_noise_floor(
        fingerprint, tmp_path / "fp", noise_floor, tmp_path / "fp-nf"
    )
    assert new_digest != digest
    reread = read_fingerprint(tmp_path / "fp-nf", expected_manifest_sha256=new_digest)
    assert reread.manifest.noise_floor == noise_floor
    assert reread.manifest.files == fingerprint.manifest.files
    assert manifest.created == fingerprint.manifest.created


def test_noise_floor_needs_a_valid_run(tmp_path: Path) -> None:
    model = FakeModel()
    adapter = adapter_for("vllm", FakeVllm(model, max_logprobs=100))
    record_fingerprint(adapter, load_prompt_set(EXAMPLE_SET), request(), tmp_path / "fp")
    fingerprint = read_fingerprint(tmp_path / "fp")
    with pytest.raises(InvalidRunError, match="effective k"):
        measure_noise_floor(adapter, fingerprint, k=10, measured="2026-12-21")
