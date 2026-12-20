from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SourceManifest:
    source_id: str
    name: str
    publisher: str
    source_url: str
    publication_period: str | None
    geographical_coverage: str | None
    update_frequency: str | None
    license: str | None = None
    status: str = "candidate"


@dataclass(frozen=True)
class AcquisitionManifest:
    source: SourceManifest
    file_path: Path
    observation_start: str | None = None
    observation_end: str | None = None
