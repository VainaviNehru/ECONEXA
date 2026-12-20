import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pdfplumber


@dataclass(frozen=True)
class PdfProfile:
    source_id: str
    source_path: str
    sha256: str
    page_count: int
    text_character_count: int
    table_count: int
    tables_with_text: int
    detected_text_preview: str

    def to_dict(self) -> dict:
        return asdict(self)


def profile_pdf(source_id: str, source_path: Path) -> PdfProfile:
    if not source_path.is_file():
        raise FileNotFoundError(source_path)

    content = source_path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    text_parts: list[str] = []
    table_count = 0
    tables_with_text = 0

    with pdfplumber.open(source_path) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            text = page.extract_text() or ""
            text_parts.append(text)
            tables = page.extract_tables() or []
            table_count += len(tables)
            for table in tables:
                if any(cell not in (None, "") for row in table for cell in row):
                    tables_with_text += 1

    text = "\n".join(text_parts)
    preview = " ".join(text[:3000].split())
    return PdfProfile(
        source_id=source_id,
        source_path=str(source_path),
        sha256=digest,
        page_count=page_count,
        text_character_count=len(text),
        table_count=table_count,
        tables_with_text=tables_with_text,
        detected_text_preview=preview,
    )


def write_profile_report(profile: PdfProfile, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "profiling_status": "pdf_structure_inspected",
        **profile.to_dict(),
    }
    with destination.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)
