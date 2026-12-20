import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import httpx


logger = logging.getLogger(__name__)

ALLOWED_SCHEMES = {"https"}


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def download_verified_resource(
    *,
    url: str,
    destination: Path,
    registry_path: Path,
    source_id: str,
    title: str,
    publisher: str,
    reference_period: str,
    timeout_seconds: float = 60.0,
) -> dict:
    from urllib.parse import urlparse

    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_SCHEMES or not parsed.netloc:
        raise ValueError("Only verified HTTPS resource URLs are allowed")
    if destination.exists():
        raise FileExistsError(
            f"Raw destination already exists; refusing to overwrite: {destination}"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with httpx.Client(follow_redirects=True, timeout=timeout_seconds) as client:
            response = client.get(url)
            response.raise_for_status()
    except (httpx.HTTPError, httpx.TimeoutException) as error:
        raise RuntimeError(f"Official resource download failed: {error}") from error

    content_type = response.headers.get("content-type", "").lower()
    suffix = destination.suffix.lower()
    if suffix == ".pdf" and "pdf" not in content_type:
        raise RuntimeError(
            f"Downloaded content is not PDF (Content-Type: {content_type or 'missing'})"
        )

    destination.write_bytes(response.content)
    record = {
        "source_id": source_id,
        "title": title,
        "publisher": publisher,
        "official_url": url,
        "reference_period": reference_period,
        "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_path": str(destination),
        "file_format": suffix.lstrip("."),
        "byte_count": len(response.content),
        "sha256": sha256_bytes(response.content),
        "http_status": response.status_code,
        "content_type": content_type,
        "status": "downloaded_pending_inspection",
    }

    registry_path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    if registry_path.exists():
        with registry_path.open("r", encoding="utf-8") as file:
            existing = json.load(file)
        if not isinstance(existing, list):
            raise RuntimeError("Dataset metadata registry must contain a JSON array")
        records = existing
    records.append(record)
    with registry_path.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2, ensure_ascii=False)

    logger.info("Downloaded official resource %s to %s", url, destination)
    return record
