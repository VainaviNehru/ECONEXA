from decimal import Decimal
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


def test_plfs_historical_preserves_null_values_and_counts() -> None:
    rows = [
        SimpleNamespace(
            indicator_code=1,
            indicator_name="LFPR (Labour Force Participation Rate, in per cent)",
            year_type="Agriculture Year",
            year="2023-24",
            frequency="Annually",
            state="All India",
            gender="male",
            sector="rural",
            age_group="15-29 years",
            weekly_status="PS+SS",
            religion="all",
            social_group="all",
            general_education="all",
            value=Decimal("65.10000"),
            unit="%",
            row_hash="a" * 64,
        ),
        SimpleNamespace(
            indicator_code=1,
            indicator_name="LFPR (Labour Force Participation Rate, in per cent)",
            year_type="Agriculture Year",
            year="2023-24",
            frequency="Annually",
            state="All India",
            gender="female",
            sector="urban",
            age_group="15-29 years",
            weekly_status="PS+SS",
            religion="other",
            social_group="all",
            general_education="all",
            value=None,
            unit="%",
            row_hash="b" * 64,
        ),
    ]

    class FakeSession:
        def __init__(self):
            self.scalars_iter = iter([2, 1])

        async def scalar(self, statement):
            return next(self.scalars_iter)

        async def execute(self, statement):
            return FakeResult(rows)

    async def override_get_db():
        yield FakeSession()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/eda/plfs-historical", params={"year": "2023-24"})
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["pagination"]["total_observations"] == 2
    assert payload["pagination"]["numeric_observations"] == 1
    assert payload["pagination"]["null_observations"] == 1
    assert payload["records"][0]["value"] == 65.1
    assert payload["records"][1]["value"] is None
    assert any("Agriculture Year 2023-24" in note for note in payload["limitations"])


def test_plfs_historical_metadata_endpoint() -> None:
    class MetadataSession:
        def __init__(self):
            self.scalars_iter = iter([5139, 5094])
            self.exec_count = 0

        async def scalar(self, statement):
            return next(self.scalars_iter)

        async def execute(self, statement):
            self.exec_count += 1
            if self.exec_count == 1:
                return FakeResult([(1, "LFPR")])
            if self.exec_count == 2:
                return FakeResult([("Agriculture Year",)])
            if self.exec_count == 3:
                return FakeResult([("2023-24",)])
            return FakeResult([("All India",)])

    async def override_get_db():
        yield MetadataSession()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/eda/plfs-historical/metadata")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is True
    assert payload["total_observations"] == 5139
    assert payload["numeric_observations"] == 5094
    assert payload["null_observations"] == 45
    assert payload["year_types"] == ["Agriculture Year"]
