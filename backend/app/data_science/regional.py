from dataclasses import asdict, dataclass
from pathlib import Path

import geopandas as gpd
import pandas as pd
import folium


@dataclass(frozen=True)
class RegionalSummary:
    geography_code: str
    geography_name: str
    row_count: int
    employed_count: int | None
    unemployed_count: int | None
    labour_force_count: int | None
    mean_unemployment_rate: float | None
    mean_participation_rate: float | None

    def to_dict(self) -> dict:
        return asdict(self)


def regional_workforce_summary(
    frame: pd.DataFrame,
    *,
    geography_column: str,
    name_column: str | None = None,
) -> list[dict]:
    if geography_column not in frame.columns:
        raise ValueError(f"Geography column not found: {geography_column}")

    group_columns = [geography_column]
    if name_column:
        if name_column not in frame.columns:
            raise ValueError(f"Geography name column not found: {name_column}")
        group_columns.append(name_column)

    summaries: list[dict] = []
    for keys, group in frame.groupby(group_columns, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        geography_code = str(keys[0])
        geography_name = str(keys[1]) if len(keys) > 1 else geography_code
        summary = RegionalSummary(
            geography_code=geography_code,
            geography_name=geography_name,
            row_count=len(group),
            employed_count=int(group["employed_count"].sum()) if "employed_count" in group else None,
            unemployed_count=int(group["unemployed_count"].sum()) if "unemployed_count" in group else None,
            labour_force_count=int(group["labour_force_count"].sum()) if "labour_force_count" in group else None,
            mean_unemployment_rate=(
                float(group["unemployment_rate"].mean())
                if "unemployment_rate" in group
                else None
            ),
            mean_participation_rate=(
                float(group["participation_rate"].mean())
                if "participation_rate" in group
                else None
            ),
        )
        summaries.append(summary.to_dict())
    return summaries


def build_choropleth(
    *,
    boundary_path: Path,
    observations: pd.DataFrame,
    boundary_code_column: str,
    observation_code_column: str,
    indicator_column: str,
    center: tuple[float, float],
    zoom_start: int = 4,
):
    boundaries = gpd.read_file(boundary_path)
    if boundary_code_column not in boundaries.columns:
        raise ValueError(f"Boundary code column not found: {boundary_code_column}")
    if observation_code_column not in observations.columns:
        raise ValueError(f"Observation code column not found: {observation_code_column}")
    if indicator_column not in observations.columns:
        raise ValueError(f"Indicator column not found: {indicator_column}")

    boundary_values = boundaries[[boundary_code_column, "geometry"]].copy()
    merged = boundary_values.merge(
        observations[[observation_code_column, indicator_column]],
        left_on=boundary_code_column,
        right_on=observation_code_column,
        how="left",
    )
    map_ = folium.Map(location=center, zoom_start=zoom_start, tiles="CartoDB dark_matter")
    folium.Choropleth(
        geo_data=merged.to_json(),
        data=merged,
        columns=[boundary_code_column, indicator_column],
        key_on=f"feature.properties.{boundary_code_column}",
        fill_color="YlOrRd",
        fill_opacity=0.75,
        line_opacity=0.5,
        nan_fill_color="gray",
        legend_name=indicator_column,
    ).add_to(map_)
    return map_
