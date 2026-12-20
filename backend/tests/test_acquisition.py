from pathlib import Path

import pandas as pd

from app.pipelines.acquisition.files import (
    extract_verified_zip,
    read_acquisition_file,
    sha256_file,
)
from app.pipelines.acquisition.manifests import AcquisitionManifest, SourceManifest
from app.pipelines.processing.quality import assess_quality


def test_csv_acquisition_and_quality(tmp_path: Path) -> None:
    source = SourceManifest(
        source_id="test-source",
        name="Test official source",
        publisher="Test publisher",
        source_url="https://example.gov.in/test",
        publication_period="2025",
        geographical_coverage="India",
        update_frequency="Annual",
    )
    path = tmp_path / "workforce.csv"
    path.write_text("state,period,employment\nMH,2025,100\nDL,2025,\nMH,2025,100\n", encoding="utf-8")
    manifest = AcquisitionManifest(source=source, file_path=path)

    frame = read_acquisition_file(manifest)
    quality = assess_quality(frame, duplicate_keys=("state",))

    assert len(frame) == 3
    assert quality.row_count == 3
    assert quality.duplicate_row_count == 1
    assert quality.duplicate_key_count["state"] == 2
    assert quality.missing_value_counts["employment"] == 1
    assert len(sha256_file(path)) == 64


def test_excel_acquisition(tmp_path: Path) -> None:
    source = SourceManifest(
        source_id="test-excel-source",
        name="Test Excel source",
        publisher="Test publisher",
        source_url="https://example.gov.in/excel",
        publication_period="2025",
        geographical_coverage="India",
        update_frequency="Annual",
    )
    path = tmp_path / "workforce.xlsx"
    pd.DataFrame({"state": ["MH"], "period": ["2025"], "employment": [100]}).to_excel(
        path, index=False
    )
    manifest = AcquisitionManifest(source=source, file_path=path)

    frame = read_acquisition_file(manifest)

    assert frame.to_dict("records") == [
        {"state": "MH", "period": 2025, "employment": 100}
    ]


def test_json_acquisition(tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_text('[{"state":"MH","period":"2025"}]', encoding="utf-8")
    source = SourceManifest(
        source_id="test-json-source",
        name="Test JSON source",
        publisher="Test publisher",
        source_url="https://example.gov.in/json",
        publication_period="2025",
        geographical_coverage="India",
        update_frequency="Annual",
    )
    manifest = AcquisitionManifest(source=source, file_path=path)

    frame = read_acquisition_file(manifest)

    assert frame.to_dict("records") == [{"state": "MH", "period": "2025"}]


def test_zip_rejects_unsafe_member(tmp_path: Path) -> None:
    import zipfile

    archive_path = tmp_path / "archive.zip"
    destination = tmp_path / "extracted"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../outside.csv", "state,period\nMH,2025\n")

    try:
        extract_verified_zip(archive_path, destination)
        raise AssertionError("Unsafe ZIP member should have been rejected")
    except ValueError as error:
        assert "Unsafe ZIP member path" in str(error)


def test_download_rejects_duplicate_destination(tmp_path: Path) -> None:
    from app.pipelines.acquisition.download import download_verified_resource

    destination = tmp_path / "report.pdf"
    destination.write_bytes(b"%PDF-test")

    try:
        download_verified_resource(
            url="https://example.gov.in/report.pdf",
            destination=destination,
            registry_path=tmp_path / "registry.json",
            source_id="test-pdf",
            title="Test PDF",
            publisher="Test publisher",
            reference_period="2025",
        )
        raise AssertionError("Existing raw destination should not be overwritten")
    except FileExistsError:
        pass
