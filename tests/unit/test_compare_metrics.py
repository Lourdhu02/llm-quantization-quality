import math
import random
from typing import Any

import pytest

from quantkld.compare import score_position
from quantkld.fingerprint import ScoredPosition
from quantkld.servers import PositionLogprobs
from tests.synthetic import perturb, random_distribution, top_entries

FLOAT64_ROUNDING_TOLERANCE = 1e-12


def approx_float64(expected: float) -> Any:
    return pytest.approx(expected, abs=FLOAT64_ROUNDING_TOLERANCE, rel=FLOAT64_ROUNDING_TOLERANCE)


def reference_position(probabilities: dict[int, float], actual_id: int = 0) -> ScoredPosition:
    ranked = sorted(probabilities.items(), key=lambda item: -item[1])
    return ScoredPosition(
        position=1,
        actual_id=actual_id,
        actual_logprob=math.log(probabilities[actual_id]),
        top_ids=tuple(token_id for token_id, _ in ranked),
        top_logprobs=tuple(math.log(value) for _, value in ranked),
    )


def reply(
    probabilities: dict[int, float], actual_id: int = 0, top: int | None = None
) -> PositionLogprobs:
    alternatives = {token_id: math.log(value) for token_id, value in probabilities.items()}
    return PositionLogprobs(
        position=1,
        actual_logprob=alternatives.get(actual_id),
        alternatives=alternatives,
        top_count=top if top is not None else len(alternatives),
    )


def full_kl(reference: list[float], quant: list[float]) -> float:
    return math.fsum(math.exp(p) * (p - q) for p, q in zip(reference, quant, strict=True))


def test_hand_computed_value_with_tail() -> None:
    score = score_position(reference_position({0: 0.5, 1: 0.3}), reply({0: 0.4, 1: 0.4}), k=2)
    expected = 0.5 * math.log(0.5 / 0.4) + 0.3 * math.log(0.3 / 0.4)
    assert score.kld == approx_float64(expected)
    assert score.kept == 2
    assert score.missing == 0
    assert not score.floored


def test_missing_id_moves_to_both_tails() -> None:
    score = score_position(reference_position({0: 0.5, 1: 0.3}), reply({0: 0.4}), k=2)
    expected = 0.5 * math.log(0.5 / 0.4) + 0.5 * math.log(0.5 / 0.6)
    assert score.kld == approx_float64(expected)
    assert score.kept == 1
    assert score.missing == 1


def test_only_first_k_reference_ids_are_used() -> None:
    reference = reference_position({0: 0.5, 1: 0.3, 2: 0.1})
    score = score_position(reference, reply({0: 0.4, 1: 0.4, 2: 0.05}), k=1)
    expected = 0.5 * math.log(0.5 / 0.4) + 0.5 * math.log(0.5 / 0.6)
    assert score.kld == approx_float64(expected)
    assert score.kept == 1


def test_identical_distributions_score_zero() -> None:
    rng = random.Random(3)
    distribution = random_distribution(rng)
    top = top_entries(distribution, 64)
    reference = ScoredPosition(
        position=1,
        actual_id=top[5][0],
        actual_logprob=top[5][1],
        top_ids=tuple(token_id for token_id, _ in top),
        top_logprobs=tuple(value for _, value in top),
    )
    same = PositionLogprobs(1, top[5][1], dict(top_entries(distribution, 20)), 20)
    score = score_position(reference, same, k=20)
    assert score.kld == approx_float64(0.0)
    assert score.top1_match
    assert score.quant_actual_logprob == score.reference_actual_logprob


def test_tiny_quant_probability_is_floored_and_counted() -> None:
    score = score_position(reference_position({0: 0.6, 1: 0.4}), reply({0: 1.0, 1: 1e-15}), k=2)
    assert score.floored
    assert math.isfinite(score.kld)


def test_tail_term_skipped_when_reference_tail_is_negligible() -> None:
    score = score_position(reference_position({0: 0.6, 1: 0.4}), reply({0: 0.5, 1: 0.5}), k=2)
    assert not score.floored
    expected = 0.6 * math.log(0.6 / 0.5) + 0.4 * math.log(0.4 / 0.5)
    assert score.kld == approx_float64(expected)


def test_top1_agreement_uses_the_quant_highest_id() -> None:
    reference = reference_position({0: 0.5, 1: 0.3})
    assert score_position(reference, reply({0: 0.6, 1: 0.2}), k=2).top1_match
    assert not score_position(reference, reply({0: 0.2, 1: 0.6}), k=2).top1_match
    assert not score_position(reference, reply({}), k=2).top1_match


def test_very_unlikely_actual_token_is_floored() -> None:
    reference = reference_position({0: 0.5, 1: 0.3})
    quant = PositionLogprobs(1, -80.0, {0: math.log(0.5), 1: math.log(0.3)}, 2)
    score = score_position(reference, quant, k=2)
    assert score.quant_actual_logprob == approx_float64(math.log(1e-12))
    assert score.floored


@pytest.mark.parametrize("seed", range(20))
def test_top_k_with_tail_is_a_lower_bound_on_full_kld(seed: int) -> None:
    rng = random.Random(seed)
    reference = random_distribution(rng)
    quant = perturb(rng, reference, scale=rng.choice([0.05, 0.5, 2.0]))
    top = top_entries(reference, 64)
    position = ScoredPosition(
        position=1,
        actual_id=top[0][0],
        actual_logprob=top[0][1],
        top_ids=tuple(token_id for token_id, _ in top),
        top_logprobs=tuple(value for _, value in top),
    )
    returned = dict(top_entries(quant, 20))
    for token_id in rng.sample(sorted(returned), 3):
        del returned[token_id]
    score = score_position(position, PositionLogprobs(1, None, returned, 17), k=20)
    assert score.kld <= full_kl(reference, quant) + 1e-12
    assert score.kld >= -1e-12
