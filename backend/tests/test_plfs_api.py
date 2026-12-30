import pytest
from decimal import Decimal

from app.pipelines.processing.plfs_api import normalize_plfs_api_response


def make_payload(rows=None):
    return {
        "statusCode": True,
        "msg": "Data fetched successfully",
        "data": rows if rows is not None else [
            {
                "year_type": "Agriculture Year",
                "year": "2023-24",
                "frequency": "Annually",
                "indicator": "LFPR (Labour Force Participation Rate, in per cent)",
                "state": "All India",
                "gender": "male",
                "sector": "rural",
                "AgeGroup": "15-29 years",
                "weekly_status": "PS+SS",
                "religion": "all",
                "socialGroup": "all",
                "General_Education": "all",
                "value": "65.1",
                "unit": "%",
            }
        ],
        "meta_data": {
            "page": 1,
            "totalRecords": 1,
            "totalPages": 1,
            "recordPerPage": 100,
        },
    }


def test_normalizes_valid_annual_lfpr_record():
    result = normalize_plfs_api_response(
        make_payload(),
        indicator_code=1,
        year_type_code=1,
    )

    assert len(result["records"]) == 1
    record = result["records"][0]
    assert record["value"] == Decimal("65.1")
    assert record["age_group"] == "15-29 years"
    assert record["general_education"] == "all"
    assert len(record["row_hash"]) == 64
    assert record["raw_row"]["General_Education"] == "all"


def test_rejects_failed_api_response():
    payload = make_payload()
    payload["statusCode"] = False

    with pytest.raises(ValueError, match="request failed"):
        normalize_plfs_api_response(payload, indicator_code=1)


def test_rejects_missing_required_field():
    payload = make_payload()
    del payload["data"][0]["socialGroup"]

    with pytest.raises(ValueError, match="missing fields"):
        normalize_plfs_api_response(payload, indicator_code=1)


def test_rejects_non_numeric_value():
    payload = make_payload()
    payload["data"][0]["value"] = "unknown"

    with pytest.raises(ValueError, match="non-numeric"):
        normalize_plfs_api_response(payload, indicator_code=1)


def test_rejects_rate_outside_valid_range():
    payload = make_payload()
    payload["data"][0]["value"] = "105.2"

    with pytest.raises(ValueError, match="outside"):
        normalize_plfs_api_response(payload, indicator_code=1)


def test_rejects_duplicate_rows_on_same_page():
    row = make_payload()["data"][0]
    payload = make_payload([row, row])

    with pytest.raises(ValueError, match="Duplicate"):
        normalize_plfs_api_response(payload, indicator_code=1)


def test_rejects_invalid_indicator_code():
    with pytest.raises(ValueError, match="Unsupported"):
        normalize_plfs_api_response(make_payload(), indicator_code=5)


def test_rejects_wrong_year_type():
    with pytest.raises(ValueError, match="does not match"):
        normalize_plfs_api_response(
            make_payload(),
            indicator_code=1,
            year_type_code=2,
        )


def test_accepts_null_value_and_distinguishes_hash_from_zero_and_string_none():
    from app.pipelines.processing.plfs_api import _row_hash

    null_row = make_payload()["data"][0] | {"value": None}
    zero_row = make_payload()["data"][0] | {"value": "0"}
    str_none_row = make_payload()["data"][0] | {"value": "None"}

    result = normalize_plfs_api_response(
        make_payload([null_row]),
        indicator_code=1,
        year_type_code=1,
    )
    assert len(result["records"]) == 1
    assert result["records"][0]["value"] is None
    assert result["records"][0]["raw_row"]["value"] is None

    h_null = _row_hash(null_row, 1)
    h_zero = _row_hash(zero_row, 1)
    h_str_none = _row_hash(str_none_row, 1)
    assert h_null == _row_hash(null_row, 1)
    assert h_null != h_zero
    assert h_null != h_str_none


def test_rejects_empty_value_string_and_non_finite_value():
    empty_payload = make_payload([make_payload()["data"][0] | {"value": ""}])
    with pytest.raises(ValueError, match="empty fields"):
        normalize_plfs_api_response(empty_payload, indicator_code=1)

    inf_payload = make_payload([make_payload()["data"][0] | {"value": "Infinity"}])
    with pytest.raises(ValueError, match="non-finite"):
        normalize_plfs_api_response(inf_payload, indicator_code=1)


def test_loader_rejects_incomplete_pagination(tmp_path):
    import asyncio
    import json
    from app.pipelines.loading.plfs_api import load_plfs_api_pages

    page = make_payload()
    page["meta_data"]["totalPages"] = 2
    page["meta_data"]["totalRecords"] = 2
    path = tmp_path / "page_001.json"
    path.write_text(json.dumps(page), encoding="utf-8")

    with pytest.raises(ValueError, match="Incomplete PLFS API download"):
        asyncio.run(
            load_plfs_api_pages(
                db=None,  # type: ignore[arg-type]
                page_paths=[path],
                indicator_code=1,
                year_type_code=1,
            )
        )
