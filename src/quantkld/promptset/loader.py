import json
import re
from pathlib import Path
from typing import Any

from quantkld.checksums import sha256_json, sha256_listing
from quantkld.jsonfields import FieldReader, JsonObject
from quantkld.promptset.model import (
    ALLOWED_LICENCES,
    GROUPS,
    ROLES,
    Prompt,
    PromptSet,
    PromptSetError,
)

PROMPT_SET_NAME = re.compile(r"^([a-z][a-z0-9_]*)-([1-9][0-9]*)$")
MAX_PROMPT_FILE_BYTES = 4 * 1024 * 1024


def parse_prompt_set_name(full_name: str) -> tuple[str, int]:
    match = PROMPT_SET_NAME.fullmatch(full_name)
    if match is None:
        raise PromptSetError(
            f"prompt set name '{full_name}' must look like <name>-<integer>, for example core-1"
        )
    return match.group(1), int(match.group(2))


def resolve_prompt_set_path(name_or_path: str, prompts_root: Path) -> Path:
    candidate = Path(name_or_path)
    if candidate.is_dir():
        return candidate
    named = prompts_root / name_or_path
    if named.is_dir():
        return named
    raise PromptSetError(f"prompt set '{name_or_path}' not found under {prompts_root}")


def load_prompt_set(directory: Path) -> PromptSet:
    name, version = parse_prompt_set_name(directory.name)
    prompts: list[Prompt] = []
    digests: list[tuple[str, str]] = []
    for group in GROUPS:
        group_dir = directory / group
        if not group_dir.is_dir():
            continue
        file_pattern = re.compile(rf"^{re.escape(group)}-[0-9]{{3}}\.json$")
        for path in sorted(group_dir.iterdir()):
            if not path.is_file():
                continue
            if not file_pattern.fullmatch(path.name):
                raise PromptSetError(f"unexpected file in prompt set: {group}/{path.name}")
            data = read_prompt_file(path)
            prompts.append(parse_prompt(data, group, path.stem))
            digests.append((f"{group}/{path.name}", sha256_json(data)))
    if not prompts:
        raise PromptSetError(f"prompt set {directory.name} has no prompts")
    return PromptSet(
        name=name, version=version, sha256=sha256_listing(digests), prompts=tuple(prompts)
    )


def read_prompt_file(path: Path) -> Any:
    if path.stat().st_size > MAX_PROMPT_FILE_BYTES:
        raise PromptSetError(
            f"prompt file {path.name} is larger than {MAX_PROMPT_FILE_BYTES} bytes"
        )
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PromptSetError(f"prompt file {path.name} is not valid UTF-8 JSON: {error}") from error


def parse_prompt(data: Any, group: str, expected_id: str) -> Prompt:
    fields = FieldReader(data, expected_id, PromptSetError)
    prompt_id = fields.string("id")
    if prompt_id != expected_id:
        raise PromptSetError(f"{expected_id}: id '{prompt_id}' does not match the file name")
    if fields.string("group") != group:
        raise PromptSetError(f"{expected_id}: group does not match its folder '{group}'")
    licence = fields.string("licence")
    if licence not in ALLOWED_LICENCES:
        raise PromptSetError(f"{expected_id}: licence '{licence}' is not allowed in a prompt set")
    source = fields.string("source")
    kind = fields.string("kind")
    if kind == "text":
        return Prompt(
            prompt_id=prompt_id,
            group=group,
            kind="text",
            source=source,
            licence=licence,
            text=fields.string("text"),
        )
    if kind == "chat":
        return Prompt(
            prompt_id=prompt_id,
            group=group,
            kind="chat",
            source=source,
            licence=licence,
            messages=parse_messages(fields),
            tools=parse_tools(fields),
        )
    raise PromptSetError(f"{expected_id}: kind must be 'text' or 'chat'")


def parse_messages(fields: FieldReader) -> tuple[JsonObject, ...]:
    messages: list[JsonObject] = []
    for message in fields.object_list("messages"):
        role = message.string("role")
        if role not in ROLES:
            raise PromptSetError(f"{message.context}: role '{role}' is not one of {sorted(ROLES)}")
        if not isinstance(message.raw("content"), str):
            raise PromptSetError(f"{message.context}: content must be a string")
        messages.append(dict(message.data))
    if not any(message["role"] == "assistant" for message in messages):
        raise PromptSetError(f"{fields.context}: a chat prompt needs at least one assistant turn")
    return tuple(messages)


def parse_tools(fields: FieldReader) -> tuple[JsonObject, ...]:
    if not fields.has("tools"):
        return ()
    return tuple(dict(tool.data) for tool in fields.object_list("tools"))
