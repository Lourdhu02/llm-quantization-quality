from dataclasses import dataclass

from quantkld.errors import ServerUnsupportedError
from quantkld.promptset.model import Prompt
from quantkld.servers.base import ServerAdapter


@dataclass(frozen=True)
class TokenisedPrompt:
    prompt_id: str
    group: str
    token_ids: tuple[int, ...]
    score_mask: tuple[bool, ...]

    @property
    def scored_positions(self) -> list[int]:
        return [index for index, scored in enumerate(self.score_mask) if scored]


def special_prefix_length(with_special: list[int], without_special: list[int]) -> int:
    extra = len(with_special) - len(without_special)
    if extra < 0 or with_special[extra:] != without_special:
        raise ServerUnsupportedError(
            "special tokens are not a plain prefix of the tokenised text; cannot build a score mask"
        )
    return extra


def tokenise_text_prompt(adapter: ServerAdapter, prompt: Prompt) -> TokenisedPrompt:
    assert prompt.text is not None
    with_special = adapter.tokenize_text(prompt.text, add_special_tokens=True)
    without_special = adapter.tokenize_text(prompt.text, add_special_tokens=False)
    start = max(1, special_prefix_length(with_special, without_special))
    return TokenisedPrompt(
        prompt_id=prompt.prompt_id,
        group=prompt.group,
        token_ids=tuple(with_special),
        score_mask=tuple(index >= start for index in range(len(with_special))),
    )


def tokenise_chat_prompt(adapter: ServerAdapter, prompt: Prompt) -> TokenisedPrompt:
    messages = list(prompt.messages)
    tools = list(prompt.tools)
    full = adapter.tokenize_chat(messages, tools, False, False)
    mask = [False] * len(full)
    for index, message in enumerate(messages):
        if message["role"] != "assistant":
            continue
        before = adapter.tokenize_chat(messages[:index], tools, True, False)
        through = adapter.tokenize_chat(messages[: index + 1], tools, False, True)
        if full[: len(before)] != before or full[: len(through)] != through:
            raise ServerUnsupportedError(
                f"{prompt.prompt_id}: the chat template does not render earlier turns as a "
                "prefix of the full conversation; cannot build a score mask"
            )
        for position in range(max(1, len(before)), len(through)):
            mask[position] = True
    return TokenisedPrompt(
        prompt_id=prompt.prompt_id,
        group=prompt.group,
        token_ids=tuple(full),
        score_mask=tuple(mask),
    )


def tokenise_prompt(adapter: ServerAdapter, prompt: Prompt) -> TokenisedPrompt:
    if prompt.kind == "text":
        return tokenise_text_prompt(adapter, prompt)
    return tokenise_chat_prompt(adapter, prompt)
