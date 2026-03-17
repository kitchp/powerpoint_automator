"""Chart generation service.

Bug fix: charts are now written to an isolated per-run directory instead of a
shared charts/ folder, preventing concurrent runs from overwriting each other.
"""

import os
import tempfile
from typing import Optional

import matplotlib
matplotlib.use("Agg")

import pandas as pd


def generate_visualization(
    data: pd.DataFrame,
    metric: str,
    output_dir: Optional[str] = None,
) -> str:
    """Generate a chart PNG for the given metric.

    Graph selection rules:
    1. date/time column + metric -> line chart
    2. categorical column + metric -> bar chart
    3. metric is numeric -> histogram
    4. fallback to first numeric column -> histogram

    Returns the absolute path to the saved PNG.
    """
    if data.empty:
        raise ValueError("Cannot visualize empty dataframe.")

    import matplotlib.pyplot as plt
    import seaborn as sns

    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix="pca_charts_")
    os.makedirs(output_dir, exist_ok=True)

    df = data.copy()
    sns.set_theme(style="whitegrid")
    plt.figure(figsize=(10, 6), dpi=150)

    time_col: Optional[str] = None
    for col in df.columns:
        if "date" in col.lower() or "week" in col.lower() or "month" in col.lower():
            time_col = col
            break
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            time_col = col
            break

    if time_col and metric in df.columns:
        try:
            df[time_col] = pd.to_datetime(df[time_col])
        except Exception:
            pass
        grouped = df.groupby(time_col, as_index=False)[metric].mean().sort_values(time_col)
        sns.lineplot(data=grouped, x=time_col, y=metric, marker="o")
        plt.title(f"{metric} Trend Over Time")
        plt.xticks(rotation=30, ha="right")
        chart_type = "line"
    elif metric in df.columns:
        categorical_candidates = [
            c
            for c in df.columns
            if c != metric
            and (
                pd.api.types.is_object_dtype(df[c])
                or pd.api.types.is_string_dtype(df[c])
                or isinstance(df[c].dtype, pd.CategoricalDtype)
            )
        ]
        if categorical_candidates:
            cat_col = categorical_candidates[0]
            grouped = df.groupby(cat_col, as_index=False)[metric].mean().sort_values(metric, ascending=False)
            sns.barplot(data=grouped, x=cat_col, y=metric)
            plt.title(f"{metric} by {cat_col}")
            plt.xticks(rotation=25, ha="right")
            chart_type = "bar"
        else:
            sns.histplot(df[metric], kde=True)
            plt.title(f"Distribution of {metric}")
            chart_type = "hist"
    else:
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        if not numeric_cols:
            raise ValueError("No numeric columns available for visualization.")
        fallback_metric = numeric_cols[0]
        sns.histplot(df[fallback_metric], kde=True)
        plt.title(f"Distribution of {fallback_metric}")
        metric = fallback_metric
        chart_type = "hist"

    plt.tight_layout()
    filename = f"{metric}_{chart_type}.png".replace(" ", "_").lower()
    out_path = os.path.join(output_dir, filename)
    plt.savefig(out_path, dpi=300)
    plt.close()
    return out_path


def generate_all_charts(data: dict, output_dir: Optional[str] = None) -> dict[str, str]:
    """Generate all standard PCA charts and return placeholder->path mapping."""
    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix="pca_charts_")

    return {
        "[[CHART_CHANNEL_PERFORMANCE]]": generate_visualization(data["media_metrics"], "ctr", output_dir),
        "[[CHART_AUDIENCE_PERFORMANCE]]": generate_visualization(data["brand_lift"], "awareness_lift_pct", output_dir),
    }
