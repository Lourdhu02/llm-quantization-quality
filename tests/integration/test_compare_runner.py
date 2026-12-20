from pathlib import Path

import pytest

from quantkld.cache import CACHE_ENV, cache_root
from quantkld.compare import ResumeStore, collect_replies, estimate_run, run_key
from quantkld.fingerprint import PromptRecord
from quantkld.servers import Mode, create_adapter
from tests.fake_servers import BASE_URL, FakeModel, FakeSglang, FakeVllm
from tests.synthetic import make_reference


def records() -> list[PromptRecord]:
    return make_reference(prompt_count=5, length=8).records


def test_collects_every_scored_position() -> None:
    server = FakeVllm(FakeModel(noise=0.3))
    adapter = create_adapter("vllm", BASE_URL, "q", transport=server.transport)
    replies = collect_replies(adapter, records(), k=20)
    assert len(server.bodies("/v1/completions")) == 5
    for record in records():
        assert sorted(replies[record.prompt_id]) == record.scored_indices


def test_concurrent_run_matches_sequential_run() -> None:
    model = FakeModel(noise=0.3)
    sequential = collect_replies(
        create_adapter("vllm", BASE_URL, "q", transport=FakeVllm(model).transport), records(), 20
    )
    concurrent = collect_replies(
        create_adapter("vllm", BASE_URL, "q", transport=FakeVllm(model).transport),
        records(),
        20,
        concurrency=4,
    )
    assert concurrent == sequential


def test_sglang_receives_reference_ids_as_named_ids() -> None:
    server = FakeSglang(FakeModel())
    adapter = create_adapter("sglang", BASE_URL, "q", transport=server.transport)
    record = records()[0]
    collect_replies(adapter, [record], k=20)
    rows = server.bodies("/generate")[0]["token_ids_logprob_rows"]
    for scored in record.positions:
        assert rows[scored.position] == list(scored.top_ids[:20])


def test_resume_skips_prompts_already_scored(tmp_path: Path) -> None:
    model = FakeModel(noise=0.3)
    store = ResumeStore(tmp_path / "run")
    first_server = FakeVllm(model)
    first = collect_replies(
        create_adapter("vllm", BASE_URL, "q", transport=first_server.transport),
        records()[:3],
        20,
        store=store,
    )
    assert store.cached_count() == 3
    second_server = FakeVllm(model)
    messages: list[str] = []
    second = collect_replies(
        create_adapter("vllm", BASE_URL, "q", transport=second_server.transport),
        records(),
        20,
        store=store,
        progress=messages.append,
    )
    assert len(second_server.bodies("/v1/completions")) == 2
    for prompt_id, replies in first.items():
        assert second[prompt_id] == replies
    assert messages[-1] == "scored 5/5 prompts"
    store.clear()
    assert store.cached_count() == 0


def test_corrupt_cache_entries_are_ignored(tmp_path: Path) -> None:
    store = ResumeStore(tmp_path / "run")
    store.directory.mkdir(parents=True)
    store.path_for(0).write_text("{broken", encoding="utf-8")
    store.path_for(1).write_text('{"prompt_id": "other", "positions": []}', encoding="utf-8")
    assert store.load(0, "p-000") is None
    assert store.load(1, "p-001") is None


def test_run_key_depends_on_every_part() -> None:
    base = run_key("a" * 64, "vllm", "m", 20, False)
    assert base == run_key("a" * 64, "vllm", "m", 20, False)
    assert (
        len(
            {
                base,
                run_key("b" * 64, "vllm", "m", 20, False),
                run_key("a" * 64, "sglang", "m", 20, False),
                run_key("a" * 64, "vllm", "n", 20, False),
                run_key("a" * 64, "vllm", "m", 32, False),
                run_key("a" * 64, "vllm", "m", 20, True),
            }
        )
        == 6
    )


def test_estimate_counts_requests_per_mode() -> None:
    estimate = estimate_run(records(), Mode.PROMPT)
    assert (estimate.prompts, estimate.positions, estimate.requests) == (5, 30, 5)
    assert estimate_run(records(), Mode.PER_POSITION).requests == 30


def test_cache_root_honours_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(CACHE_ENV, str(tmp_path / "cache"))
    assert cache_root() == tmp_path / "cache"
    monkeypatch.delenv(CACHE_ENV)
    assert cache_root().name in {"Cache", "quantkld"}


def test_platform_cache_locations(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv(CACHE_ENV, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert cache_root("win32") == tmp_path / "local" / "quantkld" / "Cache"
    assert cache_root("linux") == tmp_path / "xdg" / "quantkld"
    assert cache_root("darwin").parts[-3:] == ("Library", "Caches", "quantkld")
