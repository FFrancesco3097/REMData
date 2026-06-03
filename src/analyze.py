import os
import pandas as pd
from pathlib import Path

RAW_DATA_PATH = Path("data/olx_listings_raw.csv")
ENRICHED_DATA_PATH = Path("data/olx_listings_enriched.csv")
REPORTS_DIR = Path("reports")
CHARTS_DIR = Path("charts")
MPLCONFIG_DIR = Path("/tmp/realestateproject-matplotlib")
FEATURE_COLUMNS = [
    "has_parking",
    "has_balcony",
    "has_terrace",
    "is_renovated"
]

os.environ.setdefault("MPLCONFIGDIR", str(MPLCONFIG_DIR))

import matplotlib.pyplot as plt


def ensure_output_dirs():
    REPORTS_DIR.mkdir(exist_ok=True)
    CHARTS_DIR.mkdir(exist_ok=True)
    MPLCONFIG_DIR.mkdir(exist_ok=True)


def get_analysis_data_path():
    if ENRICHED_DATA_PATH.exists():
        return ENRICHED_DATA_PATH

    return RAW_DATA_PATH


def load_and_clean_data(path=None):
    if path is None:
        path = get_analysis_data_path()

    print(f"Loading data from {path}")
    df = pd.read_csv(path)

    df = df.dropna(subset=["price_eur", "surface_m2"])

    df = df[
        (df["surface_m2"] >= 20) &
        (df["surface_m2"] <= 300)
    ].copy()

    df = df[
        (df["price_eur"] >= 10000) &
        (df["price_eur"] <= 1000000)
    ].copy()

    df["price_per_m2"] = df["price_eur"] / df["surface_m2"]

    return df


def bool_series(df, column):
    if column not in df.columns:
        return pd.Series(False, index=df.index)

    if df[column].dtype == bool:
        return df[column].fillna(False)

    return (
        df[column]
        .fillna(False)
        .astype(str)
        .str.lower()
        .isin(["true", "1", "yes"])
    )


def analyze_rooms(df):
    summary_by_rooms = (
        df.groupby("rooms")
        .agg(
            listings=("price_eur", "count"),
            avg_price=("price_eur", "mean"),
            avg_surface=("surface_m2", "mean"),
            avg_price_m2=("price_per_m2", "mean")
        )
        .round(2)
        .sort_index()
    )

    summary_by_rooms.to_csv(REPORTS_DIR / "summary_by_rooms.csv")

    print("\n===== ROOM ANALYSIS =====")
    print(summary_by_rooms)

    plt.figure(figsize=(8, 5))
    summary_by_rooms["avg_price_m2"].plot(kind="bar")

    plt.title("Average Price per m² by Number of Rooms")
    plt.xlabel("Rooms")
    plt.ylabel("Average €/m²")

    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "avg_price_m2_by_rooms.png")
    plt.close()

    return summary_by_rooms


def analyze_neighborhoods(df):
    neighborhood_summary = (
        df.groupby("neighborhood")
        .agg(
            listings=("price_eur", "count"),
            avg_price=("price_eur", "mean"),
            avg_surface=("surface_m2", "mean"),
            avg_price_m2=("price_per_m2", "mean")
        )
        .round(2)
        .sort_values("avg_price_m2", ascending=False)
    )

    neighborhood_summary.to_csv(REPORTS_DIR / "neighborhood_summary.csv")

    print("\n===== NEIGHBORHOOD ANALYSIS =====")
    print(neighborhood_summary)

    plt.figure(figsize=(10, 6))
    neighborhood_summary["avg_price_m2"].plot(kind="bar")
    plt.title("Average Price per m² by Neighborhood")
    plt.xlabel("Neighborhood")
    plt.ylabel("Average €/m²")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "avg_price_m2_by_neighborhood.png")
    plt.close()

    return neighborhood_summary


def generate_opportunity_scores(df):
    scored_df = df.copy()
    scored_df["neighborhood_avg_price_per_m2"] = scored_df.groupby(
        "neighborhood"
    )["price_per_m2"].transform("mean")
    scored_df["opportunity_score"] = (
        scored_df["neighborhood_avg_price_per_m2"] /
        scored_df["price_per_m2"]
    )

    ranked_score_column = "opportunity_score"
    report_columns = [
        "title",
        "neighborhood",
        "price_eur",
        "surface_m2",
        "price_per_m2",
        "neighborhood_avg_price_per_m2",
        "opportunity_score"
    ]
    if "url" in scored_df.columns:
        report_columns.append("url")

    round_columns = {
        "price_per_m2": 2,
        "neighborhood_avg_price_per_m2": 2,
        "opportunity_score": 3
    }

    if "data_confidence" in scored_df.columns:
        scored_df["feature_bonus"] = sum(
            bool_series(scored_df, column).astype(float) * 0.03
            for column in FEATURE_COLUMNS
        )
        scored_df["risk_penalty"] = (
            (scored_df["neighborhood"] == "Unknown").astype(float) * 0.15 +
            (1 - scored_df["data_confidence"].fillna(0.35)) * 0.2
        )
        scored_df["adjusted_opportunity_score"] = (
            scored_df["opportunity_score"] +
            scored_df["feature_bonus"] -
            scored_df["risk_penalty"]
        )
        ranked_score_column = "adjusted_opportunity_score"
        report_columns.extend([
            "data_confidence",
            "feature_bonus",
            "risk_penalty",
            "adjusted_opportunity_score",
            "seller_type",
            "floor",
            "year_built",
            "has_parking",
            "has_balcony",
            "has_terrace",
            "is_renovated"
        ])
        round_columns.update({
            "data_confidence": 2,
            "feature_bonus": 2,
            "risk_penalty": 2,
            "adjusted_opportunity_score": 3
        })

    report_columns = [
        column for column in report_columns
        if column in scored_df.columns
    ]

    top20_opportunities = (
        scored_df[scored_df["opportunity_score"] > 1]
        [report_columns]
        .sort_values(ranked_score_column, ascending=False)
        .head(20)
        .round(round_columns)
    )

    top20_opportunities.to_csv(
        REPORTS_DIR / "top20_opportunities.csv",
        index=False
    )

    print("\n===== TOP 20 OPPORTUNITIES =====")
    print(top20_opportunities)

    return top20_opportunities


def export_top_price_per_m2(df):
    top10 = (
        df[["title", "price_eur", "surface_m2", "price_per_m2"]]
        .sort_values("price_per_m2", ascending=False)
        .head(10)
    )

    print("\n===== TOP 10 €/m² =====")
    print(top10)

    top10.to_csv(
        REPORTS_DIR / "top10_price_per_m2.csv",
        index=False
    )

    return top10


def main():
    ensure_output_dirs()
    df = load_and_clean_data()

    analyze_rooms(df)

    if "neighborhood" in df.columns:
        analyze_neighborhoods(df)
        generate_opportunity_scores(df)

    export_top_price_per_m2(df)

    print("\nReports saved to /reports")
    print("Charts saved to /charts")


if __name__ == "__main__":
    main()
