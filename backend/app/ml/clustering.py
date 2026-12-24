import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler


def cluster_regions(
    frame: pd.DataFrame,
    *,
    feature_columns: list[str],
    region_column: str,
    cluster_count: int = 3,
) -> dict[str, object]:
    missing = [column for column in feature_columns if column not in frame.columns]
    if region_column not in frame.columns:
        missing.append(region_column)
    if missing:
        raise ValueError(f"Required columns not found: {missing}")
    if len(frame) < cluster_count + 1:
        raise ValueError("Insufficient rows for clustering and silhouette validation")

    data = frame[[region_column, *feature_columns]].dropna()
    if len(data) < cluster_count + 1:
        raise ValueError("Insufficient complete rows for clustering")

    scaled = StandardScaler().fit_transform(data[feature_columns])
    model = KMeans(n_clusters=cluster_count, random_state=42, n_init=10)
    labels = model.fit_predict(scaled)

    return {
        "cluster_count": cluster_count,
        "silhouette_score": float(silhouette_score(scaled, labels)),
        "davies_bouldin_score": float(davies_bouldin_score(scaled, labels)),
        "calinski_harabasz_score": float(calinski_harabasz_score(scaled, labels)),
        "assignments": [
            {"region": str(region), "cluster": int(cluster)}
            for region, cluster in zip(data[region_column], labels)
        ],
        "limitations": [
            "Clusters describe historical similarity, not economic causality.",
            "Boundary and period comparability must be validated before interpretation.",
        ],
    }
