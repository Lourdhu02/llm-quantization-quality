from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from quantkld import __version__
from quantkld.errors import ServerUnsupportedError, UsageError
from quantkld.fingerprint.model import (
    MIN_K_REF,
    Manifest,
    ModelInfo,
    PromptSetInfo,
    ServerInfo,
    TokenizerInfo,
)
from quantkld.fingerprint.records import PromptRecord, ScoredPosition
from quantkld.fingerprint.writer import write_fingerprint
from quantkld.promptset.model import PromptSet
from quantkld.recorder.tokenization import TokenisedPrompt, tokenise_prompt
from quantkld.servers.base import PositionLogprobs, ServerAdapter
from quantkld.servers.probe import PROBE_TEXT

RECORDING_SERVERS = frozenset({"vllm", "sglang"})


@dataclass(frozen=True)
class RecordRequest:
    fingerprint_id: str
    model: ModelInfo
    tokenizer_sha256: str
    chat_template_sha256: str | None
    created: str
    k_ref: int = MIN_K_REF
    tokenizer_id: str | None = None
    tokenizer_revision: str | None = None
    batch_invariant: bool = False
    hardware: str | None = None
    server_settings: dict[str, str] = field(default_factory=dict)
    server_version: str | None = None
    probe_text: str = PROBE_TEXT
    concurrency: int = 1


def reference_position(
    prompt_id: str, token_ids: Sequence[int], reply: PositionLogprobs, k_ref: int
) -> ScoredPosition:
    context = f"{prompt_id} position {reply.position}"
    if reply.top_count < k_ref:
        raise ServerUnsupportedError(
            f"{context}: the server returned {reply.top_count} alternatives, the reference "
            f"needs {k_ref}"
        )
    if reply.actual_logprob is None:
        raise ServerUnsupportedError(f"{context}: no logprob for the actual next token")
    ranked = sorted(reply.alternatives.items(), key=lambda item: (-item[1], item[0]))[:k_ref]
    return ScoredPosition(
        position=reply.position,
        actual_id=token_ids[reply.position],
        actual_logprob=reply.actual_logprob,
        top_ids=tuple(token_id for token_id, _ in ranked),
        top_logprobs=tuple(value for _, value in ranked),
    )


def record_prompt(adapter: ServerAdapter, tokenised: TokenisedPrompt, k_ref: int) -> PromptRecord:
    positions = tokenised.scored_positions
    replies = adapter.score_prompt(tokenised.token_ids, positions, k_ref) if positions else {}
    missing = [position for position in positions if position not in replies]
    if missing:
        raise ServerUnsupportedError(
            f"{tokenised.prompt_id}: the server returned no logprobs for {len(missing)} positions"
        )
    return PromptRecord(
        prompt_id=tokenised.prompt_id,
        group=tokenised.group,
        token_ids=tokenised.token_ids,
        score_mask=tokenised.score_mask,
        positions=tuple(
            reference_position(tokenised.prompt_id, tokenised.token_ids, replies[position], k_ref)
            for position in positions
        ),
    )


def check_record_request(adapter: ServerAdapter, request: RecordRequest) -> None:
    if adapter.name not in RECORDING_SERVERS:
        raise UsageError("references are recorded on vllm or sglang only")
    if request.k_ref < MIN_K_REF:
        raise UsageError(f"--k-ref must be at least {MIN_K_REF}")


def record_fingerprint(
    adapter: ServerAdapter,
    prompt_set: PromptSet,
    request: RecordRequest,
    output: Path,
    progress: Callable[[str], None] | None = None,
) -> tuple[Manifest, str]:
    check_record_request(adapter, request)
    tokenised = [tokenise_prompt(adapter, prompt) for prompt in prompt_set.prompts]
    records: list[PromptRecord] = []
    with ThreadPoolExecutor(max_workers=max(1, request.concurrency)) as pool:
        work = pool.map(lambda item: record_prompt(adapter, item, request.k_ref), tokenised)
        for done, record in enumerate(work, 1):
            records.append(record)
            if progress is not None:
                progress(f"recorded {done}/{len(tokenised)} prompts")
    manifest = Manifest(
        fingerprint_id=request.fingerprint_id,
        model=request.model,
        tokenizer=TokenizerInfo(
            id=request.tokenizer_id,
            revision=request.tokenizer_revision,
            sha256=request.tokenizer_sha256,
            probe_text=request.probe_text,
            probe_ids=tuple(adapter.tokenize_text(request.probe_text, add_special_tokens=False)),
        ),
        chat_template_sha256=request.chat_template_sha256,
        prompt_set=PromptSetInfo(
            name=prompt_set.name, version=prompt_set.version, sha256=prompt_set.sha256
        ),
        server=ServerInfo(
            name=adapter.name,
            version=request.server_version or adapter.server_version(),
            settings=dict(request.server_settings),
        ),
        sampling=adapter.request_settings(request.k_ref),
        k_ref=request.k_ref,
        batch_invariant=request.batch_invariant,
        hardware=request.hardware,
        created=request.created,
        recorder_version=__version__,
        prompt_count=len(records),
        scored_positions=sum(len(record.positions) for record in records),
    )
    return write_fingerprint(output, manifest, records)
