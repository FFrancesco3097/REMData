import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv("data/olx_listings_raw.csv")

# Clean data
df = df.dropna(subset=["price_eur", "surface_m2"])

df = df[
    (df["surface_m2"] >= 20) &
    (df["surface_m2"] <= 300)
]

df = df[
    (df["price_eur"] >= 10000) &
    (df["price_eur"] <= 1000000)
]

# Calculate €/m²
df["price_per_m2"] = df["price_eur"] / df["surface_m2"]

# =========================
# ROOM ANALYSIS
# =========================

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

summary_by_rooms.to_csv("reports/summary_by_rooms.csv")

print("\n===== ROOM ANALYSIS =====")
print(summary_by_rooms)

# =========================
# NEIGHBORHOOD ANALYSIS
# =========================

if "neighborhood" in df.columns:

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

    neighborhood_summary.to_csv(
        "reports/neighborhood_summary.csv"
    )

    print("\n===== NEIGHBORHOOD ANALYSIS =====")
    print(neighborhood_summary)

    plt.figure(figsize=(10, 6))
    neighborhood_summary["avg_price_m2"].plot(kind="bar")
    plt.title("Average Price per m² by Neighborhood")
    plt.xlabel("Neighborhood")
    plt.ylabel("Average €/m²")
    plt.tight_layout()
    plt.savefig("charts/avg_price_m2_by_neighborhood.png")

# =========================
# ROOM CHART
# =========================

plt.figure(figsize=(8, 5))
summary_by_rooms["avg_price_m2"].plot(kind="bar")

plt.title("Average Price per m² by Number of Rooms")
plt.xlabel("Rooms")
plt.ylabel("Average €/m²")

plt.tight_layout()
plt.savefig("charts/avg_price_m2_by_rooms.png")

# =========================
# TOP 10 MOST EXPENSIVE €/m²
# =========================

top10 = (
    df[["title", "price_eur", "surface_m2", "price_per_m2"]]
    .sort_values("price_per_m2", ascending=False)
    .head(10)
)

print("\n===== TOP 10 €/m² =====")
print(top10)

top10.to_csv(
    "reports/top10_price_per_m2.csv",
    index=False
)

print("\nReports saved to /reports")
print("Charts saved to /charts")