import re
from dataclasses import dataclass, field, replace
from typing import Any

from quantkld.checksums import is_sha256_hex
from quantkld.errors import IntegrityError
from quantkld.jsonfields import FieldReader, JsonObject

FORMAT_VERSION = "0.1"
SUPPORTED_MAJOR_VERSIONS = frozenset({0})
FORMAT_VERSION_PATTERN = re.compile(r"^([0-9]+)\.([0-9]+)$")
MANIFEST_NAME = "manifest.json"
MANIFEST_DIGEST_NAME = "manifest.json.sha256"
PROMPTS_FILE_NAME = "prompts.parquet"
TOPK_FILE_PATTERN = re.compile(r"^topk-[0-9]{5}\.parquet$")
MIN_K_REF = 64
LOGPROB_BASE = "e"
LOGPROB_MODE = "raw"
SCORED_TOKENS = "prompt"


@dataclass(frozen=True)
class ModelInfo:
    id: str
    revision: str
    precision: str
    licence: str


@dataclass(frozen=True)
class TokenizerInfo:
    sha256: str
    probe_text: str
    probe_ids: tuple[int, ...]
    id: str | None = None
    revision: str | None = None


@dataclass(frozen=True)
class PromptSetInfo:
    name: str
    version: int
    sha256: str

    @property
    def full_name(self) -> str:
        return f"{self.name}-{self.version}"


@dataclass(frozen=True)
class ServerInfo:
    name: str
    version: str | None
    settings: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class NoiseFloor:
    k: int
    mean_kld: float
    ci_low: float
    ci_high: float
    server: str
    server_version: str | None
    measured: str


@dataclass(frozen=True)
class FileEntry:
    path: str
    sha256: str
    bytes: int


@dataclass(frozen=True)
class Manifest:
    fingerprint_id: str
    model: ModelInfo
    tokenizer: TokenizerInfo
    chat_template_sha256: str | None
    prompt_set: PromptSetInfo
    server: ServerInfo
    sampling: JsonObject
    k_ref: int
    batch_invariant: bool
    hardware: str | None
    created: str
    recorder_version: str
    prompt_count: int
    scored_positions: int
    noise_floor: NoiseFloor | None = None
    files: tuple[FileEntry, ...] = ()
    format_version: str = FORMAT_VERSION

    def with_files(self, files: tuple[FileEntry, ...]) -> "Manifest":
        return replace(self, files=files)

    def with_noise_floor(self, noise_floor: NoiseFloor) -> "Manifest":
        return replace(self, noise_floor=noise_floor)

    def to_json(self) -> JsonObject:
        return {
            "format_version": self.format_version,
            "id": self.fingerprint_id,
            "model": {
                "id": self.model.id,
                "revision": self.model.revision,
                "precision": self.model.precision,
                "licence": self.model.licence,
            },
            "tokenizer": {
                "id": self.tokenizer.id,
                "revision": self.tokenizer.revision,
                "sha256": self.tokenizer.sha256,
                "probe_text": self.tokenizer.probe_text,
                "probe_ids": list(self.tokenizer.probe_ids),
            },
            "chat_template": {"sha256": self.chat_template_sha256},
            "prompt_set": {
                "name": self.prompt_set.name,
                "version": self.prompt_set.version,
                "sha256": self.prompt_set.sha256,
            },
            "server": {
                "name": self.server.name,
                "version": self.server.version,
                "settings": dict(sorted(self.server.settings.items())),
            },
            "sampling": self.sampling,
            "k_ref": self.k_ref,
            "logprob_base": LOGPROB_BASE,
            "logprob_mode": LOGPROB_MODE,
            "scored_tokens": SCORED_TOKENS,
            "batch_invariant": self.batch_invariant,
            "noise_floor": noise_floor_to_json(self.noise_floor),
            "hardware": self.hardware,
            "created": self.created,
            "recorder_version": self.recorder_version,
            "counts": {"prompts": self.prompt_count, "scored_positions": self.scored_positions},
            "files": [
                {"path": entry.path, "sha256": entry.sha256, "bytes": entry.bytes}
                for entry in self.files
            ],
        }


def noise_floor_to_json(noise_floor: NoiseFloor | None) -> JsonObject | None:
    if noise_floor is None:
        return None
    return {
        "k": noise_floor.k,
        "mean_kld": noise_floor.mean_kld,
        "ci95": [noise_floor.ci_low, noise_floor.ci_high],
        "server": noise_floor.server,
        "server_version": noise_floor.server_version,
        "measured": noise_floor.measured,
    }


def parse_format_version(text: object) -> tuple[int, int]:
    if not isinstance(text, str):
        raise IntegrityError("manifest: format_version must be a string")
    match = FORMAT_VERSION_PATTERN.fullmatch(text)
    if match is None:
        raise IntegrityError(f"manifest: format_version '{text}' is not MAJOR.MINOR")
    return int(match.group(1)), int(match.group(2))


def check_format_version(text: object) -> str:
    major, _ = parse_format_version(text)
    if major not in SUPPORTED_MAJOR_VERSIONS:
        supported = ", ".join(str(version) for version in sorted(SUPPORTED_MAJOR_VERSIONS))
        raise IntegrityError(
            f"fingerprint format version {text} is not supported; this tool reads major "
            f"version {supported}"
        )
    assert isinstance(text, str)
    return text


def require_sha256(fields: FieldReader, key: str) -> str:
    value = fields.string(key)
    if not is_sha256_hex(value):
        raise fields.fail(key, "must be a lower-case SHA-256 hex digest")
    return value


def parse_noise_floor(fields: FieldReader | None) -> NoiseFloor | None:
    if fields is None:
        return None
    interval = fields.raw("ci95")
    if (
        not isinstance(interval, list)
        or len(interval) != 2
        or not all(
            isinstance(value, int | float) and not isinstance(value, bool) for value in interval
        )
    ):
        raise fields.fail("ci95", "must be a list of two numbers")
    return NoiseFloor(
        k=fields.integer("k"),
        mean_kld=fields.number("mean_kld"),
        ci_low=float(interval[0]),
        ci_high=float(interval[1]),
        server=fields.string("server"),
        server_version=fields.optional_string("server_version"),
        measured=fields.string("measured"),
    )


def manifest_from_json(data: Any) -> Manifest:
    fields = FieldReader(data, "manifest", IntegrityError)
    format_version = check_format_version(fields.raw("format_version"))
    for key, expected in (
        ("logprob_base", LOGPROB_BASE),
        ("logprob_mode", LOGPROB_MODE),
        ("scored_tokens", SCORED_TOKENS),
    ):
        if fields.string(key) != expected:
            raise fields.fail(key, f"must be '{expected}'")
    model = fields.child("model")
    tokenizer = fields.child("tokenizer")
    chat_template = fields.child("chat_template")
    prompt_set = fields.child("prompt_set")
    server = fields.child("server")
    counts = fields.child("counts")
    sampling = fields.raw("sampling")
    if not isinstance(sampling, dict):
        raise fields.fail("sampling", "must be an object")
    k_ref = fields.integer("k_ref")
    if k_ref < MIN_K_REF:
        raise fields.fail("k_ref", f"must be at least {MIN_K_REF}")
    files = tuple(
        FileEntry(
            path=entry.string("path"),
            sha256=require_sha256(entry, "sha256"),
            bytes=entry.integer("bytes"),
        )
        for entry in fields.object_list("files")
    )
    return Manifest(
        format_version=format_version,
        fingerprint_id=fields.string("id"),
        model=ModelInfo(
            id=model.string("id"),
            revision=model.string("revision"),
            precision=model.string("precision"),
            licence=model.string("licence"),
        ),
        tokenizer=TokenizerInfo(
            id=tokenizer.optional_string("id"),
            revision=tokenizer.optional_string("revision"),
            sha256=require_sha256(tokenizer, "sha256"),
            probe_text=tokenizer.string("probe_text"),
            probe_ids=tuple(tokenizer.integer_list("probe_ids")),
        ),
        chat_template_sha256=(
            require_sha256(chat_template, "sha256") if chat_template.has("sha256") else None
        ),
        prompt_set=PromptSetInfo(
            name=prompt_set.string("name"),
            version=prompt_set.integer("version"),
            sha256=require_sha256(prompt_set, "sha256"),
        ),
        server=ServerInfo(
            name=server.string("name"),
            version=server.optional_string("version"),
            settings=server.string_map("settings"),
        ),
        sampling=dict(sampling),
        k_ref=k_ref,
        batch_invariant=fields.boolean("batch_invariant"),
        noise_floor=parse_noise_floor(fields.optional_child("noise_floor")),
        hardware=fields.optional_string("hardware"),
        created=fields.string("created"),
        recorder_version=fields.string("recorder_version"),
        prompt_count=counts.integer("prompts"),
        scored_positions=counts.integer("scored_positions"),
        files=files,
    )
