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


class FakeSession:
    def __init__(self):
        self.scalar_results = iter([3, 2])
        self.execution_count = 0
        self.rows = [
            SimpleNamespace(
                geography_name="State A",
                state_code="01",
                geography_level="state_or_ut",
                unit="percent",
                participation_rate=45.2,
                employment_to_population_ratio=43.9,
                unemployment_rate=2.9,
                source_notes="Published estimate",
                age_group="all ages",
                rural_urban="all",
                gender="person",
            ),
            SimpleNamespace(
                geography_name="State B",
                state_code="02",
                geography_level="state_or_ut",
                unit="percent",
                participation_rate=51.7,
                employment_to_population_ratio=49.3,
                unemployment_rate=4.6,
                source_notes="Published estimate",
                age_group="all ages",
                rural_urban="all",
                gender="person",
            ),
        ]

    async def scalar(self, statement):
        return next(self.scalar_results)

    async def execute(self, statement):
        self.execution_count += 1
        if self.execution_count == 1:
            return FakeResult(
                [("State A", "01", 45.2), ("State B", "02", 51.7)]
            )
        return FakeResult(self.rows)


class WorkforceRowsSession:
    def __init__(self, rows):
        self.rows = rows

    async def execute(self, statement):
        return FakeResult(self.rows)


def workforce_row(
    geography: str,
    state_code: str,
    *,
    gender: str = "person",
    participation_rate: float | None = None,
    employment_to_population_ratio: float | None = None,
    unemployment_rate: float | None = None,
):
    return SimpleNamespace(
        geography_name=geography,
        state_code=state_code,
        geography_level="state_or_ut",
        unit="percent",
        participation_rate=participation_rate,
        employment_to_population_ratio=employment_to_population_ratio,
        unemployment_rate=unemployment_rate,
        source_notes="Published estimate",
        age_group="all ages",
        rural_urban="all",
        gender=gender,
    )


def test_workforce_eda_returns_published_values_and_missing_counts() -> None:
    session = FakeSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/eda/workforce",
                params={
                    "indicator": "lfpr",
                    "period": "2025",
                    "age_group": "all ages",
                    "rural_urban": "all",
                    "gender": "person",
                    "geography_level": "state_or_ut",
                    "limit": 20,
                },
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "MoSPI, PLFS Annual Report 2025"
    assert payload["source_url"].startswith("https://www.mospi.gov.in/")
    assert payload["unit"] == "percent"
    assert payload["pagination"]["total_observations"] == 3
    assert payload["pagination"]["valid_observations"] == 2
    assert payload["pagination"]["missing_indicator_observations"] == 1
    assert [row["value"] for row in payload["records"]] == [45.2, 51.7]
    assert [row["rank_low_to_high"] for row in payload["records"]] == [1, 2]
    assert [row["rank_high_to_low"] for row in payload["records"]] == [2, 1]
    assert payload["summary"]["mean"] == 48.45
    assert payload["summary"]["count"] == 2
    assert payload["outliers"]["available"] is False
    assert "respondent microdata are not loaded" in payload["limitations"][1]


def test_workforce_eda_rejects_unsupported_indicator() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/eda/workforce",
            params={"indicator": "employment_rate"},
        )

    assert response.status_code == 422


def test_workforce_eda_rejects_unsupported_age_group() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/eda/workforce",
            params={"age_group": "under 15"},
        )

    assert response.status_code == 422


def test_workforce_eda_rejects_unloaded_reference_period() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/eda/workforce",
            params={"period": "2024"},
        )

    assert response.status_code == 422


def test_workforce_eda_maps_wpr_and_unemployment_rate_fields() -> None:
    for indicator, expected in (
        ("wpr", [43.9, 49.3]),
        ("unemployment_rate", [2.9, 4.6]),
    ):
        session = FakeSession()

        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db
        try:
            with TestClient(app) as client:
                response = client.get(
                    "/api/v1/eda/workforce",
                    params={"indicator": indicator},
                )
        finally:
            app.dependency_overrides.pop(get_db, None)

        assert response.status_code == 200
        assert [row["value"] for row in response.json()["records"]] == expected


def test_workforce_comparison_returns_descriptive_matched_percentage_point_gaps() -> None:
    rows = [
        workforce_row("State A", "01", gender="male", participation_rate=55.0),
        workforce_row("State B", "02", gender="male", participation_rate=58.0),
        workforce_row("State A", "01", gender="female", participation_rate=50.0),
        workforce_row("State B", "02", gender="female", participation_rate=53.0),
    ]
    session = WorkforceRowsSession(rows)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/eda/workforce/comparison",
                params={
                    "dimension": "gender",
                    "first_group": "male",
                    "second_group": "female",
                    "indicator": "lfpr",
                },
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["matched_geographies"] == 2
    assert payload["summary"]["mean"] == 5.0
    assert payload["unit"] == "percentage_points"
    assert payload["source_url"].startswith("https://www.mospi.gov.in/")
    assert payload["inferential_test"] is None
    assert payload["records"][0]["difference_percentage_points"] == 5.0


def test_workforce_comparison_rejects_same_groups_and_unknown_categories() -> None:
    with TestClient(app) as client:
        same = client.get(
            "/api/v1/eda/workforce/comparison",
            params={"first_group": "male", "second_group": "male"},
        )
        unknown = client.get(
            "/api/v1/eda/workforce/comparison",
            params={"first_group": "unknown", "second_group": "female"},
        )

    assert same.status_code == 422
    assert unknown.status_code == 422


def test_workforce_relationships_returns_descriptive_correlations_without_p_values() -> None:
    rows = [
        workforce_row("State A", "01", participation_rate=40.0, employment_to_population_ratio=38.0, unemployment_rate=5.0),
        workforce_row("State B", "02", participation_rate=50.0, employment_to_population_ratio=47.0, unemployment_rate=6.0),
        workforce_row("State C", "03", participation_rate=60.0, employment_to_population_ratio=55.0, unemployment_rate=8.0),
    ]
    session = WorkforceRowsSession(rows)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/eda/workforce/relationships")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["complete_geographies"] == 3
    assert payload["correlations"]["pearson"]["lfpr"]["wpr"] > 0.99
    assert "p_value" not in payload["correlations"]


def test_workforce_cluster_endpoint_validates_cluster_count_and_returns_assignments() -> None:
    rows = [
        workforce_row("State A", "01", participation_rate=40.0, employment_to_population_ratio=35.0, unemployment_rate=12.0),
        workforce_row("State B", "02", participation_rate=42.0, employment_to_population_ratio=37.0, unemployment_rate=11.0),
        workforce_row("State C", "03", participation_rate=44.0, employment_to_population_ratio=39.0, unemployment_rate=11.0),
        workforce_row("State D", "04", participation_rate=60.0, employment_to_population_ratio=58.0, unemployment_rate=3.0),
        workforce_row("State E", "05", participation_rate=62.0, employment_to_population_ratio=60.0, unemployment_rate=3.0),
        workforce_row("State F", "06", participation_rate=64.0, employment_to_population_ratio=62.0, unemployment_rate=3.0),
    ]
    session = WorkforceRowsSession(rows)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/eda/workforce/clusters",
                params={"cluster_count": 2},
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["complete_geographies"] == 6
    assert len(payload["assignments"]) == 6
    assert 0 <= payload["silhouette_score"] <= 1

    with TestClient(app) as client:
        invalid = client.get(
            "/api/v1/eda/workforce/clusters",
            params={"cluster_count": 7},
        )
    assert invalid.status_code == 422
