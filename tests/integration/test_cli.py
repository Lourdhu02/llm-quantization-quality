import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from quantkld.cache import CACHE_ENV
from quantkld.checksums import sha256_bytes
from quantkld.cli.context import Context
from quantkld.cli.main import main
from quantkld.errors import ExitCode
from tests.fake_servers import (
    BASE_URL,
    FakeLlamacpp,
    FakeModel,
    FakeServer,
    FakeSglang,
    FakeTrtllm,
    FakeVllm,
    json_response,
)

EXAMPLE_SET = Path(__file__).resolve().parents[2] / "prompts" / "example-1"
QUANT_OPTIONS = [
    "--quant-format",
    "AWQ",
    "--quant-source",
    "example-org/Synthetic-AWQ@abc123",
    "--quant-setting",
    "bits=4",
    "--hardware",
    "synthetic accelerator",
    "--submitter",
    "example-user",
]


def context_for(server: FakeServer | None, messages: list[str] | None = None) -> Context:
    log = messages if messages is not None else []
    return Context(
        transport=server.transport if server is not None else None,
        today="2026-12-20",
        confirm=lambda question: False,
        progress=log.append,
    )


def server_options(name: str) -> list[str]:
    return ["--server", name, "--base-url", BASE_URL, "--model", "my-model"]


@pytest.fixture(autouse=True)
def isolated_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    cache = tmp_path / "cache"
    monkeypatch.setenv(CACHE_ENV, str(cache))
    return cache


@pytest.fixture(scope="module")
def reference(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("reference") / "synthetic@example-1"
    code = main(
        [
            "record",
            *server_options("vllm"),
            "--prompt-set",
            str(EXAMPLE_SET),
            "--model-id",
            "example/Synthetic",
            "--model-revision",
            "1" * 40,
            "--licence",
            "Apache-2.0",
            "--tokenizer-sha256",
            sha256_bytes(b"tokenizer"),
            "--chat-template-sha256",
            sha256_bytes(b"template"),
            "--batch-invariant",
            "--hardware",
            "synthetic accelerator",
            "--out",
            str(out),
        ],
        context_for(FakeVllm(FakeModel(), max_logprobs=100)),
    )
    assert code == ExitCode.SUCCESS
    return out


@pytest.fixture(scope="module")
def reference_with_floor(reference: Path) -> Path:
    out = reference.parent / "with-floor"
    code = main(
        [
            "noise-floor",
            "--fingerprint",
            str(reference),
            *server_options("vllm"),
            "--out",
            str(out),
        ],
        context_for(FakeVllm(FakeModel(), max_logprobs=100)),
    )
    assert code == ExitCode.SUCCESS
    return out


def run_compare(
    fingerprint: Path,
    server: FakeServer,
    name: str,
    out: Path,
    *extra: str,
) -> tuple[int, list[str]]:
    messages: list[str] = []
    code = main(
        [
            "compare",
            "--fingerprint",
            str(fingerprint),
            *server_options(name),
            *QUANT_OPTIONS,
            "--out",
            str(out),
            *extra,
        ],
        context_for(server, messages),
    )
    return code, messages


def only_result(directory: Path) -> dict[str, Any]:
    files = list(directory.glob("*.json"))
    assert len(files) == 1
    data: dict[str, Any] = json.loads(files[0].read_text(encoding="utf-8"))
    return data


def test_cli_record_writes_a_fingerprint(
    reference: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["validate", str(reference)]) == ExitCode.SUCCESS
    assert "fingerprint synthetic@example-1: ok" in capsys.readouterr().out


def test_cli_compare_vllm_writes_a_valid_result(
    reference_with_floor: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    isolated_cache: Path,
) -> None:
    code, messages = run_compare(
        reference_with_floor, FakeVllm(FakeModel(noise=0.05)), "vllm", tmp_path / "results"
    )
    assert code == ExitCode.SUCCESS
    result = only_result(tmp_path / "results")
    assert result["valid"] is True
    assert result["server"] == {
        "name": "vllm",
        "version": "0.35.0",
        "mode": "prompt",
        "settings": {},
    }
    assert result["checks"] == {"prompt_set": "not_checked", "tokenizer": "matched"}
    assert result["metrics"]["overall"]["coverage"] >= 0.95
    assert result["metrics"]["overall"]["mean_kld"] > 0
    assert result["inside_noise_floor"] is False
    text = json.dumps(result)
    assert "quant-host" not in text
    assert str(tmp_path) not in text
    assert "overall" in capsys.readouterr().out
    assert any(message.startswith("wrote ") for message in messages)
    assert not any((isolated_cache / "runs").glob("*/*.json"))


def test_cli_compare_reference_server_is_inside_the_noise_floor(
    reference_with_floor: Path, tmp_path: Path
) -> None:
    code, _ = run_compare(reference_with_floor, FakeVllm(FakeModel()), "vllm", tmp_path)
    assert code == ExitCode.SUCCESS
    assert only_result(tmp_path)["inside_noise_floor"] is True


def test_cli_compare_sglang_uses_named_ids(reference: Path, tmp_path: Path) -> None:
    server = FakeSglang(FakeModel(noise=0.05))
    code, _ = run_compare(reference, server, "sglang", tmp_path)
    assert code == ExitCode.SUCCESS
    assert "token_ids_logprob_rows" in server.bodies("/generate")[0]
    result = only_result(tmp_path)
    assert result["metrics"]["overall"]["coverage"] == 1.0
    assert result["metrics"]["overall"]["missing_ids"] == 0


def test_cli_compare_trtllm_without_tokenizer(reference: Path, tmp_path: Path) -> None:
    code, _ = run_compare(reference, FakeTrtllm(FakeModel(noise=0.05)), "trtllm", tmp_path)
    assert code == ExitCode.SUCCESS
    assert only_result(tmp_path)["checks"]["tokenizer"] == "unavailable"


def test_cli_compare_llamacpp_per_position(reference: Path, tmp_path: Path) -> None:
    server = FakeLlamacpp(FakeModel(noise=0.05))
    code, _ = run_compare(reference, server, "llamacpp", tmp_path, "--groups", "code", "--yes")
    assert code == ExitCode.SUCCESS
    result = only_result(tmp_path)
    assert result["server"]["mode"] == "per_position"
    assert result["partial"] is True
    assert list(result["metrics"]["groups"]) == ["code"]
    assert len(server.bodies("/completion")) == result["metrics"]["overall"]["positions"]


def test_cli_compare_missing_metadata_is_written_but_invalid(
    reference: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        [
            "compare",
            "--fingerprint",
            str(reference),
            *server_options("vllm"),
            "--out",
            str(tmp_path),
            "--json",
        ],
        context_for(FakeVllm(FakeModel(noise=0.05))),
    )
    assert code == ExitCode.INVALID_RUN
    printed = json.loads(capsys.readouterr().out)
    assert printed["valid"] is False
    assert "metadata: quant format missing" in printed["problems"]
    assert only_result(tmp_path) == printed


def test_cli_compare_tokenizer_mismatch(reference: Path, tmp_path: Path) -> None:
    server = FakeVllm(FakeModel())
    server.routes[("POST", "/tokenize")] = lambda body: json_response({"tokens": [9, 9, 9]})
    code, _ = run_compare(reference, server, "vllm", tmp_path)
    assert code == ExitCode.MISMATCH
    assert not list(tmp_path.glob("*.json"))


def test_cli_compare_prompt_set_check(reference: Path, tmp_path: Path) -> None:
    code, _ = run_compare(
        reference, FakeVllm(FakeModel()), "vllm", tmp_path, "--prompt-set", str(EXAMPLE_SET)
    )
    assert code == ExitCode.SUCCESS
    assert only_result(tmp_path)["checks"]["prompt_set"] == "matched"
    other = tmp_path / "other-1" / "code"
    other.mkdir(parents=True)
    (other / "code-001.json").write_text(
        json.dumps(
            {
                "id": "code-001",
                "group": "code",
                "kind": "text",
                "text": "x",
                "source": "synthetic",
                "licence": "CC0-1.0",
            }
        ),
        encoding="utf-8",
    )
    code, _ = run_compare(
        reference,
        FakeVllm(FakeModel()),
        "vllm",
        tmp_path / "out",
        "--prompt-set",
        str(tmp_path / "other-1"),
    )
    assert code == ExitCode.MISMATCH


def test_cli_compare_server_with_too_few_alternatives(reference: Path, tmp_path: Path) -> None:
    code, _ = run_compare(reference, FakeVllm(FakeModel(), max_logprobs=10), "vllm", tmp_path)
    assert code == ExitCode.SERVER_UNSUPPORTED


def test_cli_compare_unreachable_server(reference: Path, tmp_path: Path) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    context = Context(
        transport=httpx.MockTransport(refuse), today="2026-12-20", progress=lambda message: None
    )
    code = main(
        [
            "compare",
            "--fingerprint",
            str(reference),
            *server_options("vllm"),
            "--out",
            str(tmp_path),
        ],
        context,
    )
    assert code == ExitCode.SERVER_UNSUPPORTED


def test_cli_compare_rejects_tampered_fingerprint(reference: Path, tmp_path: Path) -> None:
    copy = tmp_path / "copy"
    copy.mkdir()
    for path in reference.iterdir():
        (copy / path.name).write_bytes(path.read_bytes())
    target = copy / "prompts.parquet"
    target.write_bytes(target.read_bytes()[:-1] + b"\x00")
    code, _ = run_compare(copy, FakeVllm(FakeModel()), "vllm", tmp_path / "out")
    assert code == ExitCode.INTEGRITY


def test_cli_usage_errors(reference: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, _ = run_compare(reference, FakeVllm(FakeModel()), "vllm", tmp_path, "--k", "65")
    assert code == ExitCode.USAGE
    code, _ = run_compare(reference, FakeVllm(FakeModel()), "vllm", tmp_path, "--groups", "poems")
    assert code == ExitCode.USAGE
    monkeypatch.delenv("QUANTKLD_TEST_KEY", raising=False)
    code, _ = run_compare(
        reference, FakeVllm(FakeModel()), "vllm", tmp_path, "--api-key-env", "QUANTKLD_TEST_KEY"
    )
    assert code == ExitCode.USAGE
    with pytest.raises(SystemExit) as raised:
        main(["compare", "--server", "ollama"])
    assert raised.value.code == ExitCode.USAGE


def test_cli_long_runs_need_confirmation(reference: Path, tmp_path: Path) -> None:
    code, _ = run_compare(reference, FakeLlamacpp(FakeModel()), "llamacpp", tmp_path)
    assert code == ExitCode.USAGE
    assert not list(tmp_path.glob("*.json"))


def test_cli_api_key_comes_from_the_environment(
    reference: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QUANTKLD_TEST_KEY", "secret-token")
    server = FakeVllm(FakeModel())
    code, _ = run_compare(reference, server, "vllm", tmp_path, "--api-key-env", "QUANTKLD_TEST_KEY")
    assert code == ExitCode.SUCCESS
    assert server.headers[0]["authorization"] == "Bearer secret-token"
    assert "secret-token" not in json.dumps(only_result(tmp_path))


def test_cli_validate_and_report(
    reference: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    results = tmp_path / "results" / "synthetic@example-1"
    run_compare(reference, FakeVllm(FakeModel(noise=0.05)), "vllm", results)
    result_file = next(results.glob("*.json"))
    assert main(["validate", str(result_file)]) == ExitCode.SUCCESS
    assert "ok" in capsys.readouterr().out
    assert main(["report", str(tmp_path / "results"), "--out", str(tmp_path / "site")]) == 0
    assert (tmp_path / "site" / "index.html").is_file()
    assert "1 result files, 1 rows" in capsys.readouterr().out
    partial = tmp_path / "partial"
    run_compare(reference, FakeVllm(FakeModel(noise=0.05)), "vllm", partial, "--groups", "chat")
    assert main(["validate", str(next(partial.glob("*.json"))), "--json"]) == (ExitCode.INVALID_RUN)
    assert "partial runs cannot be submitted" in capsys.readouterr().out
    assert main(["validate", str(tmp_path / "missing")]) == ExitCode.USAGE


def test_cli_probe(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["probe", *server_options("sglang")], context_for(FakeSglang(FakeModel()))) == 0
    assert "named-id scoring: yes" in capsys.readouterr().out
    code = main(
        ["probe", "--base-url", BASE_URL, "--model", "m", "--json"],
        context_for(FakeVllm(FakeModel())),
    )
    assert code == ExitCode.SUCCESS
    printed = json.loads(capsys.readouterr().out)
    assert printed["suggested"] == "vllm"
    assert [report["server"] for report in printed["reports"]] == [
        "vllm",
        "sglang",
        "trtllm",
        "llamacpp",
    ]
    code = main(["probe", *server_options("trtllm")], context_for(FakeVllm(FakeModel())))
    assert code == ExitCode.SERVER_UNSUPPORTED


def test_cli_fingerprints_list_fetch_and_compare_by_id(
    reference: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    files = {path.name: path.read_bytes() for path in reference.iterdir()}
    digest = sha256_bytes(files["manifest.json"])
    index = {
        "index_format": 1,
        "fingerprints": [
            {
                "id": "synthetic@example-1",
                "model_id": "example/Synthetic",
                "model_revision": "1" * 40,
                "precision": "BF16",
                "licence": "Apache-2.0",
                "prompt_set": "example-1",
                "k_ref": 64,
                "url": "https://files.example.invalid/fp/",
                "manifest_sha256": digest,
                "status": "current",
                "noise_floor": None,
            }
        ],
    }
    index_path = tmp_path / "index.json"
    index_path.write_text(json.dumps(index), encoding="utf-8")
    vllm = FakeVllm(FakeModel(noise=0.05))

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "files.example.invalid":
            return httpx.Response(200, content=files[request.url.path.rsplit("/", 1)[-1]])
        return vllm.handler(request)

    context = Context(
        transport=httpx.MockTransport(handler), today="2026-12-20", progress=lambda message: None
    )
    assert (
        main(["fingerprints", "list", "--index", str(index_path), "--model", "synth"], context) == 0
    )
    assert "synthetic@example-1" in capsys.readouterr().out
    assert (
        main(["fingerprints", "list", "--index", str(index_path), "--model", "none"], context) == 0
    )
    assert "no fingerprints found" in capsys.readouterr().out
    assert (
        main(["fingerprints", "fetch", "synthetic@example-1", "--index", str(index_path)], context)
        == 0
    )
    assert "synthetic@example-1" in capsys.readouterr().out
    code = main(
        [
            "compare",
            "--fingerprint",
            "synthetic@example-1",
            *server_options("vllm"),
            *QUANT_OPTIONS,
            "--out",
            str(tmp_path / "results"),
        ],
        context,
    )
    assert code == ExitCode.SUCCESS
    assert only_result(tmp_path / "results")["fingerprint"]["manifest_sha256"] == digest
