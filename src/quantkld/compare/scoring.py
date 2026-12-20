from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from quantkld.compare.aggregate import PromptTotals, Summary, summarise
from quantkld.compare.metrics import score_position
from quantkld.fingerprint.records import PromptRecord
from quantkld.jsonfields import JsonObject
from quantkld.servers.base import PositionLogprobs

Replies = Mapping[str, Mapping[int, PositionLogprobs]]


@dataclass(frozen=True)
class Comparison:
    k: int
    overall: Summary
    groups: dict[str, Summary]
    expected_positions: int
    missing_positions: int
    min_top_count: int | None

    def metrics_json(self) -> JsonObject:
        return {
            "overall": self.overall.to_json(),
            "groups": {group: summary.to_json() for group, summary in self.groups.items()},
        }


def score_replies(records: Sequence[PromptRecord], replies: Replies, k: int) -> Comparison:
    totals: list[PromptTotals] = []
    expected = 0
    missing = 0
    top_counts: list[int] = []
    for record in records:
        prompt_totals = PromptTotals(prompt_id=record.prompt_id, group=record.group)
        prompt_replies = replies.get(record.prompt_id, {})
        for reference in record.positions:
            expected += 1
            reply = prompt_replies.get(reference.position)
            if reply is None:
                missing += 1
                continue
            top_counts.append(reply.top_count)
            prompt_totals.add(score_position(reference, reply, k))
        totals.append(prompt_totals)
    groups: dict[str, Summary] = {}
    for group in dict.fromkeys(record.group for record in records):
        group_totals = [prompt for prompt in totals if prompt.group == group and prompt.positions]
        if group_totals:
            groups[group] = summarise(group_totals, k)
    return Comparison(
        k=k,
        overall=summarise(totals, k),
        groups=groups,
        expected_positions=expected,
        missing_positions=missing,
        min_top_count=min(top_counts) if top_counts else None,
    )
