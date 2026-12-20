import json
import shutil
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quantkld.checksums import sha256_json
from quantkld.fingerprint.records import PromptRecord
from quantkld.jsonfields import JsonObject
from quantkld.servers.base import Mode, PositionLogprobs, ServerAdapter

ProgressCallback = Callable[[str], None]
PromptReplies = dict[int, PositionLogprobs]


@dataclass(frozen=True)
class Estimate:
    prompts: int
    positions: int
    requests: int


def estimate_run(records: Sequence[PromptRecord], mode: Mode) -> Estimate:
    positions = sum(len(record.positions) for record in records)
    scored_prompts = sum(1 for record in records if record.positions)
    requests = scored_prompts if mode is Mode.PROMPT else positions
    return Estimate(prompts=len(records), positions=positions, requests=requests)


def run_key(manifest_sha256: str, server: str, model: str, k: int, named_ids: bool) -> str:
    identity = {
        "fingerprint": manifest_sha256,
        "server": server,
        "model": model,
        "k": k,
        "named_ids": named_ids,
    }
    return sha256_json(identity)[:24]


def replies_to_json(prompt_id: str, replies: PromptReplies) -> JsonObject:
    return {
        "prompt_id": prompt_id,
        "positions": [
            {
                "position": reply.position,
                "actual_logprob": reply.actual_logprob,
                "top_count": reply.top_count,
                "alternatives": [
                    [token_id, value] for token_id, value in reply.alternatives.items()
                ],
            }
            for reply in replies.values()
        ],
    }


def replies_from_json(data: Any, prompt_id: str) -> PromptReplies | None:
    if not isinstance(data, dict) or data.get("prompt_id") != prompt_id:
        return None
    try:
        replies: PromptReplies = {}
        for item in data["positions"]:
            actual = item["actual_logprob"]
            replies[int(item["position"])] = PositionLogprobs(
                position=int(item["position"]),
                actual_logprob=None if actual is None else float(actual),
                alternatives={
                    int(token_id): float(value) for token_id, value in item["alternatives"]
                },
                top_count=int(item["top_count"]),
            )
    except (KeyError, TypeError, ValueError):
        return None
    return replies


class ResumeStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    @classmethod
    def for_run(cls, root: Path, key: str) -> "ResumeStore":
        return cls(root / "runs" / key)

    def path_for(self, index: int) -> Path:
        return self.directory / f"{index:05d}.json"

    def load(self, index: int, prompt_id: str) -> PromptReplies | None:
        path = self.path_for(index)
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None
        return replies_from_json(data, prompt_id)

    def save(self, index: int, prompt_id: str, replies: PromptReplies) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.path_for(index)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(replies_to_json(prompt_id, replies)), encoding="utf-8")
        temporary.replace(path)

    def cached_count(self) -> int:
        if not self.directory.is_dir():
            return 0
        return sum(1 for _ in self.directory.glob("*.json"))

    def clear(self) -> None:
        shutil.rmtree(self.directory, ignore_errors=True)


def named_ids_for(record: PromptRecord, k: int) -> list[list[int]]:
    return [list(scored.top_ids[:k]) for scored in record.positions]


def collect_replies(
    adapter: ServerAdapter,
    records: Sequence[PromptRecord],
    k: int,
    concurrency: int = 1,
    store: ResumeStore | None = None,
    progress: ProgressCallback | None = None,
) -> dict[str, PromptReplies]:
    named = adapter.capabilities.named_ids

    def score(item: tuple[int, PromptRecord]) -> tuple[str, PromptReplies]:
        index, record = item
        if store is not None:
            cached = store.load(index, record.prompt_id)
            if cached is not None:
                return record.prompt_id, cached
        positions = [scored.position for scored in record.positions]
        replies: PromptReplies = {}
        if positions:
            replies = adapter.score_prompt(
                record.token_ids, positions, k, named_ids_for(record, k) if named else None
            )
        if store is not None:
            store.save(index, record.prompt_id, replies)
        return record.prompt_id, replies

    results: dict[str, PromptReplies] = {}
    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        for done, (prompt_id, replies) in enumerate(pool.map(score, enumerate(records)), 1):
            results[prompt_id] = replies
            if progress is not None:
                progress(f"scored {done}/{len(records)} prompts")
    return results
