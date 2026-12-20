import math
from dataclasses import dataclass

from quantkld.fingerprint.records import ScoredPosition
from quantkld.servers.base import PositionLogprobs

PROBABILITY_FLOOR = 1e-12
LOG_PROBABILITY_FLOOR = math.log(PROBABILITY_FLOOR)
TAIL_SKIP_THRESHOLD = 1e-9


@dataclass(frozen=True)
class PositionScore:
    kld: float
    top1_match: bool
    reference_actual_logprob: float
    quant_actual_logprob: float | None
    kept: int
    missing: int
    floored: bool


def floored_probability(probability: float) -> tuple[float, bool]:
    if probability < PROBABILITY_FLOOR:
        return PROBABILITY_FLOOR, True
    return probability, False


def quant_top_id(reply: PositionLogprobs) -> int | None:
    if not reply.alternatives:
        return None
    return min(reply.alternatives, key=lambda token_id: (-reply.alternatives[token_id], token_id))


def score_position(reference: ScoredPosition, reply: PositionLogprobs, k: int) -> PositionScore:
    kld = 0.0
    floored = False
    reference_kept = 0.0
    quant_kept = 0.0
    kept = 0
    for token_id, reference_logprob in zip(
        reference.top_ids[:k], reference.top_logprobs[:k], strict=True
    ):
        quant_logprob = reply.alternatives.get(token_id)
        if quant_logprob is None:
            continue
        kept += 1
        reference_probability = math.exp(reference_logprob)
        quant_probability = math.exp(quant_logprob)
        reference_kept += reference_probability
        quant_kept += quant_probability
        quant_probability, was_floored = floored_probability(quant_probability)
        floored = floored or was_floored
        kld += reference_probability * (reference_logprob - math.log(quant_probability))
    reference_tail = max(0.0, 1.0 - reference_kept)
    if reference_tail >= TAIL_SKIP_THRESHOLD:
        quant_tail, was_floored = floored_probability(1.0 - quant_kept)
        floored = floored or was_floored
        kld += reference_tail * (math.log(reference_tail) - math.log(quant_tail))
    quant_actual = reply.actual_logprob
    if quant_actual is not None and quant_actual < LOG_PROBABILITY_FLOOR:
        quant_actual = LOG_PROBABILITY_FLOOR
        floored = True
    return PositionScore(
        kld=kld,
        top1_match=quant_top_id(reply) == reference.top_ids[0],
        reference_actual_logprob=reference.actual_logprob,
        quant_actual_logprob=quant_actual,
        kept=kept,
        missing=min(k, len(reference.top_ids)) - kept,
        floored=floored,
    )
