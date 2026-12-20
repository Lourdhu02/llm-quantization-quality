import pytest

from quantkld.compare import (
    Comparison,
    Thresholds,
    check_effective_k,
    inside_noise_floor,
    run_problems,
    score_replies,
)
from quantkld.errors import ServerUnsupportedError
from quantkld.fingerprint import NoiseFloor
from quantkld.servers import PositionLogprobs
from tests.quant_replies import drop_position, replies_for
from tests.synthetic import make_reference

FLOAT64_ROUNDING_TOLERANCE = 1e-12


def noise_floor(low: float, high: float, k: int = 20) -> NoiseFloor:
    return NoiseFloor(
        k=k,
        mean_kld=(low + high) / 2,
        ci_low=low,
        ci_high=high,
        server="vllm",
        server_version="0.35.0",
        measured="2026-12-20",
    )


def test_reference_against_itself_scores_zero() -> None:
    reference = make_reference(prompt_count=4, length=10)
    comparison = score_replies(reference.records, replies_for(reference, noise=0.0), k=20)
    overall = comparison.overall
    assert overall.mean_kld == pytest.approx(0.0, abs=FLOAT64_ROUNDING_TOLERANCE)
    assert overall.top1_agreement == 1.0
    assert overall.coverage == 1.0
    assert overall.ppl_ratio == pytest.approx(1.0, abs=FLOAT64_ROUNDING_TOLERANCE)
    assert comparison.missing_positions == 0
    assert sorted(comparison.groups) == ["chat", "code", "long_document", "tool_call_json"]
    assert run_problems(comparison, []) == []


def test_more_noise_gives_larger_kld() -> None:
    reference = make_reference(prompt_count=6, length=12)
    small = score_replies(reference.records, replies_for(reference, noise=0.1), k=20)
    large = score_replies(reference.records, replies_for(reference, noise=1.0), k=20)
    assert 0 < small.overall.mean_kld < large.overall.mean_kld
    assert large.overall.top1_agreement <= small.overall.top1_agreement


def test_missing_positions_make_the_run_incomplete() -> None:
    reference = make_reference(prompt_count=2, length=6)
    replies = drop_position(replies_for(reference, noise=0.0), reference.records[0])
    comparison = score_replies(reference.records, replies, k=20)
    assert comparison.missing_positions == 1
    assert comparison.expected_positions == 8
    assert any(problem.startswith("completeness") for problem in run_problems(comparison, []))


def test_problems_cover_coverage_floors_k_and_metadata() -> None:
    reference = make_reference(prompt_count=2, length=6)
    comparison = score_replies(reference.records, replies_for(reference, noise=0.0, k=10), k=10)
    strict = Thresholds(min_effective_k=20, min_coverage=0.95, max_floored_share=-1.0)
    problems = run_problems(comparison, ["quant format"], strict)
    assert any(problem.startswith("effective k") for problem in problems)
    assert any(problem.startswith("floors") for problem in problems)
    assert "metadata: quant format missing" in problems
    low_coverage = score_replies(reference.records, replies_for(reference, noise=0.0, k=10), k=20)
    assert any(problem.startswith("coverage") for problem in run_problems(low_coverage, []))


def test_effective_k_check() -> None:
    reference = make_reference(prompt_count=1, length=4)
    comparison = score_replies(reference.records, replies_for(reference, noise=0.0, k=10), k=20)
    with pytest.raises(ServerUnsupportedError, match="only 10 alternatives"):
        check_effective_k(comparison, named_ids=False)
    check_effective_k(comparison, named_ids=True)


def test_noise_floor_overlap() -> None:
    reference = make_reference(prompt_count=4, length=8)
    comparison: Comparison = score_replies(
        reference.records, replies_for(reference, noise=0.0), k=20
    )
    assert inside_noise_floor(comparison, noise_floor(0.0, 0.01)) is True
    assert inside_noise_floor(comparison, noise_floor(0.5, 0.6)) is False
    assert inside_noise_floor(comparison, noise_floor(0.0, 0.01, k=32)) is None
    assert inside_noise_floor(comparison, None) is None


def test_per_group_summaries_only_include_their_prompts() -> None:
    reference = make_reference(prompt_count=4, length=8)
    replies = replies_for(reference, noise=0.5)
    comparison = score_replies(reference.records, replies, k=20)
    assert sum(summary.positions for summary in comparison.groups.values()) == (
        comparison.overall.positions
    )
    for summary in comparison.groups.values():
        assert summary.prompts == 1


def test_reply_without_alternatives_counts_as_fully_missing() -> None:
    reference = make_reference(prompt_count=1, length=4)
    record = reference.records[0]
    replies = {
        record.prompt_id: {
            scored.position: PositionLogprobs(scored.position, None, {}, 0)
            for scored in record.positions
        }
    }
    comparison = score_replies(reference.records, replies, k=20)
    assert comparison.overall.coverage == 0.0
    assert comparison.overall.actual_missing == comparison.overall.positions
    assert comparison.overall.ppl_ratio is None
