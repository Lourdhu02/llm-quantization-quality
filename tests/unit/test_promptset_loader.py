import json
from pathlib import Path
from typing import Any

import pytest

from quantkld.promptset import (
    PromptSetError,
    load_prompt_set,
    parse_prompt_set_name,
    resolve_prompt_set_path,
)

EXAMPLE_SET = Path(__file__).resolve().parents[2] / "prompts" / "example-1"


def write_prompt(root: Path, folder: str, number: int, **overrides: Any) -> Path:
    prompt_id = f"{folder}-{number:03d}"
    data: dict[str, Any] = {
        "id": prompt_id,
        "group": folder,
        "kind": "text",
        "text": f"synthetic text {number}",
        "source": "synthetic",
        "licence": "CC0-1.0",
    }
    data.update(overrides)
    path = root / folder / f"{prompt_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_parse_prompt_set_name() -> None:
    assert parse_prompt_set_name("core-1") == ("core", 1)
    assert parse_prompt_set_name("example-12") == ("example", 12)
    for bad in ["core", "core-0", "Core-1", "core-1.1", "-1"]:
        with pytest.raises(PromptSetError):
            parse_prompt_set_name(bad)


def test_example_set_loads_in_group_order() -> None:
    prompt_set = load_prompt_set(EXAMPLE_SET)
    assert prompt_set.full_name == "example-1"
    assert [prompt.group for prompt in prompt_set.prompts] == [
        "code",
        "chat",
        "tool_call_json",
        "long_document",
    ]
    tool_prompt = prompt_set.prompts[2]
    assert tool_prompt.kind == "chat"
    assert tool_prompt.tools[0]["function"]["name"] == "get_weather"


def test_digest_ignores_formatting_but_not_content(tmp_path: Path) -> None:
    root = tmp_path / "demo-1"
    path = write_prompt(root, "code", 1)
    first = load_prompt_set(root).sha256
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(data, indent=4).replace("\n", "\r\n"), encoding="utf-8")
    assert load_prompt_set(root).sha256 == first
    write_prompt(root, "code", 1, text="changed")
    assert load_prompt_set(root).sha256 != first


def test_files_sorted_within_group(tmp_path: Path) -> None:
    root = tmp_path / "demo-1"
    write_prompt(root, "code", 2)
    write_prompt(root, "code", 1)
    ids = [prompt.prompt_id for prompt in load_prompt_set(root).prompts]
    assert ids == ["code-001", "code-002"]


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"id": "code-009"}, "does not match the file name"),
        ({"group": "chat"}, "group does not match"),
        ({"licence": "CC-BY-SA-4.0"}, "not allowed"),
        ({"kind": "audio"}, "kind must be"),
        ({"kind": "chat", "messages": [{"role": "user", "content": "hi"}]}, "assistant turn"),
        ({"kind": "chat", "messages": [{"role": "robot", "content": "hi"}]}, "role 'robot'"),
        ({"kind": "chat", "messages": [{"role": "assistant", "content": 3}]}, "content"),
    ],
)
def test_rejects_bad_prompts(tmp_path: Path, overrides: dict[str, Any], message: str) -> None:
    root = tmp_path / "demo-1"
    write_prompt(root, "code", 1, **overrides)
    with pytest.raises(PromptSetError, match=message):
        load_prompt_set(root)


def test_rejects_unexpected_files_and_empty_sets(tmp_path: Path) -> None:
    root = tmp_path / "demo-1"
    (root / "code").mkdir(parents=True)
    with pytest.raises(PromptSetError, match="no prompts"):
        load_prompt_set(root)
    (root / "code" / "notes.txt").write_text("x", encoding="utf-8")
    with pytest.raises(PromptSetError, match="unexpected file"):
        load_prompt_set(root)


def test_rejects_invalid_json(tmp_path: Path) -> None:
    root = tmp_path / "demo-1"
    (root / "code").mkdir(parents=True)
    (root / "code" / "code-001.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(PromptSetError, match="not valid UTF-8 JSON"):
        load_prompt_set(root)


def test_resolve_by_name_or_path(tmp_path: Path) -> None:
    root = tmp_path / "demo-1"
    write_prompt(root, "code", 1)
    assert resolve_prompt_set_path("demo-1", tmp_path) == root
    assert resolve_prompt_set_path(str(root), tmp_path / "elsewhere") == root
    with pytest.raises(PromptSetError, match="not found"):
        resolve_prompt_set_path("missing-1", tmp_path)
