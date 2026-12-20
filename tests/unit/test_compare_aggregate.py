import math

import pytest

from quantkld.compare import PositionScore, PromptTotals, percentile, summarise
from quantkld.compare.aggregate import bootstrap_interval
from quantkld.errors import InvalidRunError

FLOAT64_ROUNDING_TOLERANCE = 1e-12


def totals(prompt_id: str, klds: list[float], group: str = "code") -> PromptTotals:
    prompt = PromptTotals(prompt_id=prompt_id, group=group)
    for kld in klds:
        prompt.add(
            PositionScore(
                kld=kld,
                top1_match=kld < 0.1,
                reference_actual_logprob=-1.0,
                quant_actual_logprob=-1.5,
                kept=19,
                missing=1,
                floored=False,
            )
        )
    return prompt


def test_percentile_interpolates_linearly() -> None:
    values = [0.0, 1.0, 2.0, 3.0, 4.0]
    assert percentile(values, 0.0) == 0.0
    assert percentile(values, 1.0) == 4.0
    assert percentile(values, 0.5) == 2.0
    assert percentile(values, 0.99) == pytest.approx(3.96, abs=FLOAT64_ROUNDING_TOLERANCE)
    assert percentile([7.0], 0.3) == 7.0
    with pytest.raises(ValueError, match="empty"):
        percentile([], 0.5)


def test_summary_is_token_weighted() -> None:
    summary = summarise([totals("a", [0.0, 0.0, 0.0]), totals("b", [0.4])], k=20)
    assert summary.positions == 4
    assert summary.prompts == 2
    assert summary.mean_kld == pytest.approx(0.1, abs=FLOAT64_ROUNDING_TOLERANCE)
    assert summary.top1_agreement == 0.75
    assert summary.coverage == pytest.approx(19 / 20)
    assert summary.missing_ids == 4
    assert summary.ppl_ratio == pytest.approx(math.exp(0.5), abs=FLOAT64_ROUNDING_TOLERANCE)
    assert summary.actual_missing == 0


def test_bootstrap_is_deterministic_and_brackets_the_mean() -> None:
    prompts = [totals(f"p{index}", [0.01 * index, 0.02 * index]) for index in range(1, 30)]
    first = bootstrap_interval(prompts)
    assert first == bootstrap_interval(prompts)
    summary = summarise(prompts, k=20)
    assert summary.ci_low <= summary.mean_kld <= summary.ci_high
    assert summary.ci_low < summary.ci_high


def test_bootstrap_of_constant_prompts_is_a_point() -> None:
    prompts = [totals(f"p{index}", [0.25, 0.25]) for index in range(5)]
    low, high = bootstrap_interval(prompts, resamples=50)
    assert low == pytest.approx(0.25, abs=FLOAT64_ROUNDING_TOLERANCE)
    assert high == pytest.approx(0.25, abs=FLOAT64_ROUNDING_TOLERANCE)


def test_missing_actual_logprobs_are_left_out_of_perplexity() -> None:
    prompt = PromptTotals(prompt_id="a", group="chat")
    prompt.add(PositionScore(0.0, True, -1.0, None, 20, 0, False))
    prompt.add(PositionScore(0.0, True, -2.0, -2.0, 20, 0, False))
    summary = summarise([prompt], k=20)
    assert summary.actual_missing == 1
    assert summary.ppl_ratio == pytest.approx(1.0, abs=FLOAT64_ROUNDING_TOLERANCE)


def test_empty_run_cannot_be_summarised() -> None:
    with pytest.raises(InvalidRunError, match="no scored positions"):
        summarise([PromptTotals(prompt_id="a", group="code")], k=20)


def test_percentile_of_equal_values_returns_that_value_exactly() -> None:
    value = 0.1 + 0.2
    values = [value] * 7
    for fraction in (0.025, 0.5, 0.975, 0.99):
        assert percentile(values, fraction) == value
