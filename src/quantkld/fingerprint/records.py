import math
from collections.abc import Sequence
from dataclasses import dataclass

from quantkld.errors import IntegrityError
from quantkld.promptset.model import GROUPS

LOGPROB_UPPER_TOLERANCE = 1e-4


@dataclass(frozen=True)
class ScoredPosition:
    position: int
    actual_id: int
    actual_logprob: float
    top_ids: tuple[int, ...]
    top_logprobs: tuple[float, ...]


@dataclass(frozen=True)
class PromptRecord:
    prompt_id: str
    group: str
    token_ids: tuple[int, ...]
    score_mask: tuple[bool, ...]
    positions: tuple[ScoredPosition, ...]

    @property
    def scored_indices(self) -> list[int]:
        return [index for index, scored in enumerate(self.score_mask) if scored]


def check_logprob(value: float, context: str) -> None:
    if not math.isfinite(value) or value > LOGPROB_UPPER_TOLERANCE:
        raise IntegrityError(f"{context}: logprob {value} is not a finite value at or below 0")


def check_position(record: PromptRecord, scored: ScoredPosition, k_ref: int) -> None:
    context = f"prompt {record.prompt_id} position {scored.position}"
    if scored.actual_id != record.token_ids[scored.position]:
        raise IntegrityError(f"{context}: actual id does not match the prompt's token ids")
    check_logprob(scored.actual_logprob, context)
    if len(scored.top_ids) != k_ref or len(scored.top_logprobs) != k_ref:
        raise IntegrityError(f"{context}: expected {k_ref} alternatives")
    if len(set(scored.top_ids)) != k_ref or min(scored.top_ids) < 0:
        raise IntegrityError(f"{context}: alternative ids must be distinct and non-negative")
    previous = math.inf
    for value in scored.top_logprobs:
        check_logprob(value, context)
        if value > previous:
            raise IntegrityError(f"{context}: alternatives are not sorted by logprob")
        previous = value


def check_record(record: PromptRecord, k_ref: int) -> None:
    context = f"prompt {record.prompt_id}"
    if record.group not in GROUPS:
        raise IntegrityError(f"{context}: unknown group '{record.group}'")
    if len(record.token_ids) != len(record.score_mask):
        raise IntegrityError(f"{context}: token ids and score mask differ in length")
    if record.token_ids and min(record.token_ids) < 0:
        raise IntegrityError(f"{context}: token ids must be non-negative")
    if record.score_mask and record.score_mask[0]:
        raise IntegrityError(f"{context}: position 0 cannot be scored")
    if [scored.position for scored in record.positions] != record.scored_indices:
        raise IntegrityError(f"{context}: stored positions do not match the score mask")
    for scored in record.positions:
        check_position(record, scored, k_ref)


def check_records(records: Sequence[PromptRecord], k_ref: int) -> int:
    seen: set[str] = set()
    total = 0
    for record in records:
        if record.prompt_id in seen:
            raise IntegrityError(f"prompt id {record.prompt_id} appears twice")
        seen.add(record.prompt_id)
        check_record(record, k_ref)
        total += len(record.positions)
    return total
