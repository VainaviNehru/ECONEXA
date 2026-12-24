from datetime import datetime, timezone
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import get_db
from app.main import app


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


def test_sources_and_imports_endpoints_return_lineage() -> None:
    source_id = uuid.uuid4()
    run_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    class LineageSession:
        def __init__(self):
            self.call = 0

        async def execute(self, statement):
            self.call += 1
            if self.call == 1:
                return FakeResult(
                    [
                        SimpleNamespace(
                            id=source_id,
                            name="AISHE",
                            publisher="Ministry of Education",
                            source_url="https://aishe.gov.in/",
                            publication_period="Academic year",
                            geographical_coverage="India",
                            update_frequency="Annual",
                            license=None,
                            status="candidate",
                            metadata_json={},
                            created_at=now,
                        )
                    ]
                )
            return FakeResult(
                [
                    SimpleNamespace(
                        id=run_id,
                        ingestion_id=None,
                        source_id=source_id,
                        dataset_key="aishe-ger",
                        original_filename="aishe_ger_long.csv",
                        sha256="a" * 64,
                        processing_version="phase16-v1",
                        validation_status="Warning",
                        import_status="completed",
                        record_count=3312,
                        inserted_count=2971,
                        rejected_count=341,
                        report={"rejection_reasons": {"missing_ger": 283}},
                        started_at=now,
                        completed_at=now,
                    )
                ]
            )

    session = LineageSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            sources_res = client.get("/api/v1/sources")
            imports_res = client.get("/api/v1/data/imports")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert sources_res.status_code == 200
    assert sources_res.json()[0]["name"] == "AISHE"
    assert imports_res.status_code == 200
    assert imports_res.json()[0]["dataset_key"] == "aishe-ger"
    assert imports_res.json()[0]["rejected_count"] == 341


def test_education_coverage_endpoint_returns_coalesced_geographies_and_editions() -> None:
    class CoverageSession:
        def __init__(self):
            self.call = 0

        async def execute(self, statement):
            self.call += 1
            if self.call == 1:
                return FakeResult([("state_or_ut",), ("country",)])
            if self.call == 2:
                return FakeResult([("Kerala",), ("All India",)])
            if self.call == 3:
                return FakeResult([("2023-24",), ("2022-23",)])
            return FakeResult([("aishe-2023-24",), ("aishe-2022-23",)])

    session = CoverageSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/data/education/coverage")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["geography_levels"] == ["country", "state_or_ut"]
    assert payload["geographies"] == ["All India", "Kerala"]
    assert payload["academic_years"] == ["2022-23", "2023-24"]
    assert payload["report_editions"] == ["aishe-2022-23", "aishe-2023-24"]


def test_database_error_returns_clean_503_json_response() -> None:
    class BrokenSession:
        async def execute(self, statement):
            raise SQLAlchemyError("connection refused")

        async def scalar(self, statement):
            raise SQLAlchemyError("connection refused")

    session = BrokenSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/v1/data/imports")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"].lower()
