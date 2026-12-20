import pandas as pd

from app.pipelines.loading.postgres import _report_edition_groups


def test_report_edition_grouping_preserves_overlapping_source_editions() -> None:
    frame = pd.DataFrame(
        [
            {
                "source_id": "aishe-2022-23",
                "geography": "Kerala",
                "category": "All",
                "gender": "Both",
                "academic_year": "2022-23",
                "ger": 25.0,
            },
            {
                "source_id": "aishe-2023-24",
                "geography": "Kerala",
                "category": "All",
                "gender": "Both",
                "academic_year": "2022-23",
                "ger": 25.0,
            },
            {
                "source_id": "aishe-2023-24",
                "geography": "Kerala",
                "category": "All",
                "gender": "Both",
                "academic_year": "2022-23",
                "ger": 26.0,
            },
            {
                "source_id": "aishe-2023-24",
                "geography": "Kerala",
                "category": "All",
                "gender": "Both",
                "academic_year": "2022-23",
                "ger": None,
            },
        ]
    )

    groups = _report_edition_groups(frame, dataset_key="aishe-ger")

    key = ("Kerala", "All", "2022-23", "Both", 25.0)
    assert groups[key] == {"aishe-2022-23": 1, "aishe-2023-24": 1}
    assert len(groups) == 1
