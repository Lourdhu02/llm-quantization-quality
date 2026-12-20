import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, field

from quantkld.compare.metrics import PositionScore
from quantkld.errors import InvalidRunError
from quantkld.jsonfields import JsonObject

BOOTSTRAP_RESAMPLES = 1000
BOOTSTRAP_SEED = 0
INTERVAL_LOW = 0.025
INTERVAL_HIGH = 0.975


def percentile(sorted_values: Sequence[float], fraction: float) -> float:
    if not sorted_values:
        raise ValueError("percentile of an empty sequence")
    rank = fraction * (len(sorted_values) - 1)
    lower = math.floor(rank)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = rank - lower
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * weight


@dataclass
class PromptTotals:
    prompt_id: str
    group: str
    klds: list[float] = field(default_factory=list)
    top1_matches: int = 0
    kept: int = 0
    missing: int = 0
    floored: int = 0
    actual_count: int = 0
    reference_nll: float = 0.0
    quant_nll: float = 0.0

    @property
    def positions(self) -> int:
        return len(self.klds)

    def add(self, score: PositionScore) -> None:
        self.klds.append(score.kld)
        self.top1_matches += int(score.top1_match)
        self.kept += score.kept
        self.missing += score.missing
        self.floored += int(score.floored)
        if score.quant_actual_logprob is not None:
            self.actual_count += 1
            self.reference_nll -= score.reference_actual_logprob
            self.quant_nll -= score.quant_actual_logprob


@dataclass(frozen=True)
class Summary:
    prompts: int
    positions: int
    mean_kld: float
    ci_low: float
    ci_high: float
    kld_p99: float
    top1_agreement: float
    ppl_ratio: float | None
    coverage: float
    missing_ids: int
    floored_positions: int
    actual_missing: int

    @property
    def floored_share(self) -> float:
        return self.floored_positions / self.positions

    def to_json(self) -> JsonObject:
        return {
            "prompts": self.prompts,
            "positions": self.positions,
            "mean_kld": self.mean_kld,
            "mean_kld_ci95": [self.ci_low, self.ci_high],
            "kld_p99": self.kld_p99,
            "top1_agreement": self.top1_agreement,
            "ppl_ratio": self.ppl_ratio,
            "coverage": self.coverage,
            "missing_ids": self.missing_ids,
            "floored_positions": self.floored_positions,
            "floored_share": self.floored_share,
            "actual_missing": self.actual_missing,
        }


def bootstrap_interval(
    totals: Sequence[PromptTotals],
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float]:
    sums = [math.fsum(prompt.klds) for prompt in totals]
    counts = [prompt.positions for prompt in totals]
    rng = random.Random(seed)
    count = len(totals)
    means: list[float] = []
    for _ in range(resamples):
        picks = [rng.randrange(count) for _ in range(count)]
        positions = sum(counts[index] for index in picks)
        if positions:
            means.append(math.fsum(sums[index] for index in picks) / positions)
    means.sort()
    return percentile(means, INTERVAL_LOW), percentile(means, INTERVAL_HIGH)


def summarise(
    totals: Sequence[PromptTotals],
    k: int,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> Summary:
    scored = [prompt for prompt in totals if prompt.positions]
    positions = sum(prompt.positions for prompt in scored)
    if not positions:
        raise InvalidRunError("no scored positions to summarise")
    klds = sorted(kld for prompt in scored for kld in prompt.klds)
    actual_count = sum(prompt.actual_count for prompt in scored)
    ppl_ratio = None
    if actual_count:
        nll_difference = sum(prompt.quant_nll - prompt.reference_nll for prompt in scored)
        ppl_ratio = math.exp(nll_difference / actual_count)
    ci_low, ci_high = bootstrap_interval(scored, resamples, seed)
    return Summary(
        prompts=len(scored),
        positions=positions,
        mean_kld=math.fsum(klds) / positions,
        ci_low=ci_low,
        ci_high=ci_high,
        kld_p99=percentile(klds, 0.99),
        top1_agreement=sum(prompt.top1_matches for prompt in scored) / positions,
        ppl_ratio=ppl_ratio,
        coverage=sum(prompt.kept for prompt in scored) / (positions * k),
        missing_ids=sum(prompt.missing for prompt in scored),
        floored_positions=sum(prompt.floored for prompt in scored),
        actual_missing=positions - actual_count,
    )
