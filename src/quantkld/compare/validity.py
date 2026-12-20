from dataclasses import dataclass

from quantkld.compare.scoring import Comparison
from quantkld.errors import ServerUnsupportedError
from quantkld.fingerprint.model import NoiseFloor

MIN_EFFECTIVE_K = 20
MIN_COVERAGE = 0.95
MAX_FLOORED_SHARE = 0.001


@dataclass(frozen=True)
class Thresholds:
    min_effective_k: int = MIN_EFFECTIVE_K
    min_coverage: float = MIN_COVERAGE
    max_floored_share: float = MAX_FLOORED_SHARE


def check_effective_k(comparison: Comparison, named_ids: bool) -> None:
    if named_ids or comparison.min_top_count is None:
        return
    if comparison.min_top_count < comparison.k:
        raise ServerUnsupportedError(
            f"the server returned only {comparison.min_top_count} alternatives at some "
            f"positions, fewer than k={comparison.k}"
        )


def run_problems(
    comparison: Comparison,
    missing_metadata: list[str],
    thresholds: Thresholds | None = None,
) -> list[str]:
    limits = thresholds or Thresholds()
    problems: list[str] = []
    if comparison.missing_positions:
        problems.append(
            f"completeness: {comparison.missing_positions} of "
            f"{comparison.expected_positions} positions missing"
        )
    if comparison.k < limits.min_effective_k:
        problems.append(f"effective k: k={comparison.k} is below {limits.min_effective_k}")
    overall = comparison.overall
    if overall.coverage < limits.min_coverage:
        problems.append(f"coverage: {overall.coverage:.4f} is below {limits.min_coverage}")
    if overall.floored_share > limits.max_floored_share:
        problems.append(
            f"floors: {overall.floored_share:.4%} of positions floored, above "
            f"{limits.max_floored_share:.1%}"
        )
    problems.extend(f"metadata: {name} missing" for name in missing_metadata)
    return problems


def inside_noise_floor(comparison: Comparison, noise_floor: NoiseFloor | None) -> bool | None:
    if noise_floor is None or noise_floor.k != comparison.k:
        return None
    overall = comparison.overall
    return overall.ci_low <= noise_floor.ci_high and noise_floor.ci_low <= overall.ci_high
