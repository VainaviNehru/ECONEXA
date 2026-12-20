import hashlib
import json
import zipfile
from io import BytesIO
from pathlib import Path

import pandas as pd

from app.pipelines.acquisition.manifests import AcquisitionManifest


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_acquisition_file(manifest: AcquisitionManifest) -> pd.DataFrame:
    path = manifest.file_path
    if not path.is_file():
        raise FileNotFoundError(f"Acquisition file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    if suffix == ".json":
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        if isinstance(payload, list):
            return pd.json_normalize(payload)
        if isinstance(payload, dict):
            for key in ("data", "records", "items", "results"):
                if isinstance(payload.get(key), list):
                    return pd.json_normalize(payload[key])
            return pd.json_normalize([payload])
    raise ValueError(f"Unsupported acquisition file format: {suffix}")


def extract_verified_zip(path: Path, destination: Path) -> list[Path]:
    destination.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    destination_resolved = destination.resolve()

    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue

            member_path = (destination / member.filename).resolve()
            if destination_resolved not in member_path.parents:
                raise ValueError(f"Unsafe ZIP member path: {member.filename}")

            member_path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, member_path.open("wb") as target:
                target.write(source.read())
            extracted.append(member_path)
    return extracted
