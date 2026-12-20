import math
import random
from dataclasses import dataclass, field

from quantkld.checksums import sha256_bytes
from quantkld.fingerprint import (
    Manifest,
    ModelInfo,
    PromptRecord,
    PromptSetInfo,
    ScoredPosition,
    ServerInfo,
    TokenizerInfo,
)

VOCAB_SIZE = 200
GROUP_CYCLE = ("code", "chat", "tool_call_json", "long_document")


def log_softmax(logits: list[float]) -> list[float]:
    peak = max(logits)
    total = math.log(sum(math.exp(value - peak) for value in logits))
    return [value - peak - total for value in logits]


def random_distribution(rng: random.Random, vocab_size: int = VOCAB_SIZE) -> list[float]:
    return log_softmax([rng.gauss(0.0, 3.0) for _ in range(vocab_size)])


def perturb(rng: random.Random, logprobs: list[float], scale: float) -> list[float]:
    return log_softmax([value + rng.gauss(0.0, scale) for value in logprobs])


def top_entries(logprobs: list[float], count: int) -> list[tuple[int, float]]:
    ranked = sorted(range(len(logprobs)), key=lambda index: (-logprobs[index], index))
    return [(index, logprobs[index]) for index in ranked[:count]]


@dataclass
class SyntheticReference:
    records: list[PromptRecord]
    distributions: dict[tuple[str, int], list[float]] = field(default_factory=dict)


def make_reference(
    seed: int = 0,
    prompt_count: int = 4,
    length: int = 10,
    k_ref: int = 64,
    vocab_size: int = VOCAB_SIZE,
) -> SyntheticReference:
    rng = random.Random(seed)
    reference = SyntheticReference(records=[])
    for prompt_index in range(prompt_count):
        prompt_id = f"p-{prompt_index:03d}"
        token_ids = tuple(rng.randrange(vocab_size) for _ in range(length))
        score_mask = tuple(position >= 2 for position in range(length))
        positions = []
        for position in range(length):
            if not score_mask[position]:
                continue
            distribution = random_distribution(rng, vocab_size)
            reference.distributions[(prompt_id, position)] = distribution
            top = top_entries(distribution, k_ref)
            actual_id = token_ids[position]
            positions.append(
                ScoredPosition(
                    position=position,
                    actual_id=actual_id,
                    actual_logprob=distribution[actual_id],
                    top_ids=tuple(index for index, _ in top),
                    top_logprobs=tuple(value for _, value in top),
                )
            )
        reference.records.append(
            PromptRecord(
                prompt_id=prompt_id,
                group=GROUP_CYCLE[prompt_index % len(GROUP_CYCLE)],
                token_ids=token_ids,
                score_mask=score_mask,
                positions=tuple(positions),
            )
        )
    return reference


def make_manifest(records: list[PromptRecord], k_ref: int = 64) -> Manifest:
    return Manifest(
        fingerprint_id="synthetic@example-1",
        model=ModelInfo(
            id="example/synthetic", revision="0" * 40, precision="BF16", licence="Apache-2.0"
        ),
        tokenizer=TokenizerInfo(
            sha256=sha256_bytes(b"tokenizer"),
            probe_text="probe text",
            probe_ids=(11, 12, 13),
        ),
        chat_template_sha256=sha256_bytes(b"template"),
        prompt_set=PromptSetInfo(name="example", version=1, sha256=sha256_bytes(b"prompts")),
        server=ServerInfo(name="vllm", version="0.0.0-synthetic", settings={"dtype": "bfloat16"}),
        sampling={"temperature": 0.0, "max_new_tokens": 1},
        k_ref=k_ref,
        batch_invariant=True,
        hardware="synthetic",
        created="2026-12-20",
        recorder_version="0.1.0.dev0",
        prompt_count=len(records),
        scored_positions=sum(len(record.positions) for record in records),
    )
