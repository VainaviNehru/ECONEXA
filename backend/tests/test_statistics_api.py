from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.analytics import EducationObservation


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self):
        self.rows = [
            SimpleNamespace(
                geography_name="State A",
                state_code="State A",
                geography_level="state_or_ut",
                discipline="All",
                gender="Both",
                academic_year="2023-24",
                source_edition="aishe-2023-24",
                gross_enrolment_ratio=20.0,
                gender_parity_index=None,
            ),
            SimpleNamespace(
                geography_name="State B",
                state_code="State B",
                geography_level="state_or_ut",
                discipline="All",
                gender="Both",
                academic_year="2023-24",
                source_edition="aishe-2023-24",
                gross_enrolment_ratio=30.0,
                gender_parity_index=None,
            ),
        ]

    async def execute(self, statement):
        if statement.column_descriptions[0].get("name") == "EducationObservation":
            return FakeResult(self.rows)
        if len(statement.column_descriptions) == 2:
            return FakeResult([("All", "Both"), ("All", "Female"), ("All", "Male")])
        return FakeResult([("aishe-2023-24", "2023-24")])

    async def scalar(self, statement):
        return None


def test_statistics_api_response_has_explicit_inference_limitations() -> None:
    session = FakeSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/statistics/education/descriptive",
                params={
                    "indicator": "ger",
                    "report_edition": "aishe-2023-24",
                    "academic_year": "2023-24",
                    "category": "All",
                },
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["count"] == 2
    assert payload["confidence_interval"]["available"] is True
    assert payload["confidence_interval"]["population_inference_validated"] is False
    assert payload["filters"]["report_edition"] == "aishe-2023-24"


def test_frequency_endpoint_validates_report_row_counts() -> None:
    session = FakeSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/statistics/education/frequencies",
                params={
                    "indicator": "ger",
                    "report_edition": "aishe-2023-24",
                    "academic_year": "2023-24",
                },
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["record_basis"].startswith("source-reported")
    assert payload["gender_frequency"]["total"] == 3


def test_hypothesis_catalogue_marks_unavailable_workforce_tests() -> None:
    session = FakeSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/hypothesis-tests")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    hypotheses = payload["hypotheses"]
    workforce = next(item for item in hypotheses if item["id"] == "workforce_hypotheses")
    assert workforce["available"] is False
    assert payload["workforce_observations_available"] is False
    assert "Descriptive group comparisons are available" in workforce["limitations"]
    assert "cannot be justified" in workforce["limitations"]


def test_category_hypothesis_returns_exploratory_scope_and_missing_blocks() -> None:
    session = FakeSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/hypothesis-tests/education/categories")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["hypothesis_id"] == "ger_category_differences"
    assert payload["source"] == "AISHE"
    assert payload["inference_scope"] == "exploratory_geography_level_only"
    assert payload["sample_size_complete_blocks"] == 0
    assert payload["p_value_raw"] is None


def test_gender_comparison_returns_hypothesis_and_assumption_fields() -> None:
    rows = []
    for geography, female, male in [
        ("A", 52.0, 50.0),
        ("B", 54.0, 51.0),
        ("C", 56.0, 52.0),
        ("D", 58.0, 53.0),
    ]:
        for gender, value in [("Female", female), ("Male", male)]:
            rows.append(
                SimpleNamespace(
                    geography_name=geography,
                    state_code=geography,
                    geography_level="state_or_ut",
                    discipline="All",
                    gender=gender,
                    academic_year="2023-24",
                    source_edition="aishe-2023-24",
                    gross_enrolment_ratio=value,
                    gender_parity_index=None,
                )
            )
    session = FakeSession()
    session.rows = rows

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/statistics/education/comparison")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["hypothesis_id"] == "ger_gender_difference"
    assert payload["matched_geographies"] == 4
    assert payload["p_value_raw"] == payload["paired_t_p_value"]
    assert payload["test_statistic"] is not None
    assert payload["effect_size"]["name"] == "Cohen's dz"
    assert payload["assumption_checks"]["survey_design"]["status"] == "unavailable"
    assert payload["inference_status"] == "exploratory_not_population_inference"


def test_hypothesis_endpoint_validates_alpha() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/hypothesis-tests/education/categories",
            params={"alpha": 1},
        )

    assert response.status_code == 422


def test_period_hypothesis_requires_three_comparable_years() -> None:
    session = FakeSession()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/hypothesis-tests/education/periods")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 422
    assert "At least three comparable academic years" in response.json()["detail"]


def test_category_hypothesis_rejects_duplicate_matched_rows() -> None:
    session = FakeSession()
    session.rows.append(session.rows[0])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/hypothesis-tests/education/categories")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 409
    assert "Duplicate geography/category" in response.json()["detail"]


def test_education_associations_use_matched_ger_and_gpi_rows() -> None:
    rows = []
    for index, (ger, gpi) in enumerate(
        [(20.0, 0.9), (24.0, 1.0), (23.0, 1.1), (31.0, 1.2), (29.0, 1.3), (37.0, 1.4)]
    ):
        geography = f"State {index}"
        rows.extend(
            [
                SimpleNamespace(
                    geography_name=geography,
                    state_code=geography,
                    geography_level="state_or_ut",
                    discipline="All",
                    gender="Both",
                    academic_year="2023-24",
                    source_edition="aishe-2023-24",
                    gross_enrolment_ratio=ger,
                    gender_parity_index=None,
                ),
                SimpleNamespace(
                    geography_name=geography,
                    state_code=geography,
                    geography_level="state_or_ut",
                    discipline="All",
                    gender=None,
                    academic_year="2023-24",
                    source_edition="aishe-2023-24",
                    gross_enrolment_ratio=None,
                    gender_parity_index=gpi,
                ),
            ]
        )
    session = FakeSession()
    session.rows = rows

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/statistics/education/associations")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "AISHE"
    assert payload["matched_geographies"] == 6
    assert payload["correlations"]["pearson"]["confidence_interval"]["lower"] is not None
    assert payload["regression"]["coefficients"]["gpi"]["confidence_low"] is not None


def test_education_association_endpoint_validates_confidence() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/statistics/education/associations",
            params={"confidence": 1},
        )

    assert response.status_code == 422
