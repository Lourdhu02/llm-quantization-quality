import random

from quantkld.fingerprint import PromptRecord
from quantkld.servers import PositionLogprobs
from tests.synthetic import SyntheticReference, perturb, top_entries


def replies_for(
    reference: SyntheticReference,
    noise: float,
    k: int = 20,
    seed: int = 7,
) -> dict[str, dict[int, PositionLogprobs]]:
    rng = random.Random(seed)
    replies: dict[str, dict[int, PositionLogprobs]] = {}
    for record in reference.records:
        prompt_replies: dict[int, PositionLogprobs] = {}
        for scored in record.positions:
            distribution = reference.distributions[(record.prompt_id, scored.position)]
            quant = perturb(rng, distribution, noise) if noise > 0 else distribution
            prompt_replies[scored.position] = PositionLogprobs(
                position=scored.position,
                actual_logprob=quant[scored.actual_id],
                alternatives=dict(top_entries(quant, k)),
                top_count=k,
            )
        replies[record.prompt_id] = prompt_replies
    return replies


def drop_position(
    replies: dict[str, dict[int, PositionLogprobs]], record: PromptRecord
) -> dict[str, dict[int, PositionLogprobs]]:
    trimmed = {prompt_id: dict(values) for prompt_id, values in replies.items()}
    del trimmed[record.prompt_id][record.positions[0].position]
    return trimmed
