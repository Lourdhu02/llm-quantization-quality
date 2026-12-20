import shutil
from collections.abc import Callable
from pathlib import Path

from quantkld.checksums import sha256_file
from quantkld.compare.runner import ResumeStore, collect_replies
from quantkld.compare.scoring import Comparison, score_replies
from quantkld.compare.validity import check_effective_k, run_problems
from quantkld.errors import IntegrityError, InvalidRunError
from quantkld.fingerprint.model import Manifest, NoiseFloor
from quantkld.fingerprint.reader import Fingerprint
from quantkld.fingerprint.writer import prepare_output_directory, write_manifest
from quantkld.servers.base import ServerAdapter


def measure_noise_floor(
    adapter: ServerAdapter,
    fingerprint: Fingerprint,
    k: int,
    measured: str,
    concurrency: int = 1,
    store: ResumeStore | None = None,
    progress: Callable[[str], None] | None = None,
    server_version: str | None = None,
) -> tuple[NoiseFloor, Comparison]:
    replies = collect_replies(adapter, fingerprint.records, k, concurrency, store, progress)
    comparison = score_replies(fingerprint.records, replies, k)
    check_effective_k(comparison, adapter.capabilities.named_ids)
    problems = run_problems(comparison, [])
    if problems:
        raise InvalidRunError("noise floor run is not valid: " + "; ".join(problems))
    noise_floor = NoiseFloor(
        k=k,
        mean_kld=comparison.overall.mean_kld,
        ci_low=comparison.overall.ci_low,
        ci_high=comparison.overall.ci_high,
        server=adapter.name,
        server_version=server_version or adapter.server_version(),
        measured=measured,
    )
    return noise_floor, comparison


def write_with_noise_floor(
    fingerprint: Fingerprint, source: Path, noise_floor: NoiseFloor, output: Path
) -> tuple[Manifest, str]:
    prepare_output_directory(output)
    for entry in fingerprint.manifest.files:
        target = output / entry.path
        shutil.copyfile(source / entry.path, target)
        if sha256_file(target) != entry.sha256:
            raise IntegrityError(f"{entry.path} changed while it was copied")
    manifest = fingerprint.manifest.with_noise_floor(noise_floor)
    return manifest, write_manifest(output, manifest)
