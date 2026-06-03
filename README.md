# Mureș Real Estate Intelligence

Real estate market intelligence for Târgu Mureș listings. The project scrapes OLX/Storia apartment listings, enriches listing data, calculates price per square meter, and surfaces market opportunities for agencies, investors, and developers.

## Current Features

- Scrapes apartment listings into `data/olx_listings_raw.csv`
- Enriches listings from individual detail pages into `data/olx_listings_enriched.csv`
- Cleans invalid price and surface values before analysis
- Calculates `price_per_m2` for every valid listing
- Generates room-based and neighborhood-based summaries in `reports/`
- Generates charts in `charts/`
- Exports the top 10 most expensive listings by price per square meter
- Exports top undervalued opportunities to `reports/top20_opportunities.csv`
- Provides a Streamlit dashboard for exploring all analyzed listings

## Initial Findings

### Highest Identified €/m²

| Neighborhood | Avg €/m² |
| ------------ | -------- |
| Cornișa      | 2218     |
| 7 Noiembrie  | 2178     |
| Unirii       | 2066     |
| Tudor        | 2051     |

### Best Value Areas

| Neighborhood | Avg €/m² |
| ------------ | -------- |
| Mureșeni     | 1508     |
| Dâmbu        | 1748     |

## v0.2 Opportunity Score Engine

The opportunity score identifies listings that appear undervalued compared to their neighborhood average:

```text
opportunity_score = neighborhood_avg_price_per_m2 / listing_price_per_m2
```

A score above `1` means the listing is priced below its neighborhood average on a price-per-square-meter basis.

Run the analysis:

```bash
python src/analyze.py
```

The top undervalued listings are exported to:

```text
reports/top20_opportunities.csv
```

The report includes `title`, `neighborhood`, `price_eur`, `surface_m2`, `price_per_m2`, `neighborhood_avg_price_per_m2`, and `opportunity_score`. When enriched data is available, it also includes confidence and feature signals.

## v0.3 Detail Enrichment

The scraper can visit individual listing pages and extract additional intelligence signals:

- `description`
- `floor`
- `year_built`
- `seller_type`
- `has_parking`
- `has_balcony`
- `has_terrace`
- `is_renovated`
- `data_confidence`

Run a full scrape with detail enrichment:

```bash
python src/scrape_olx.py
```

Run a faster raw-only scrape:

```bash
python src/scrape_olx.py --skip-enrichment
```

Limit the scrape during development:

```bash
python src/scrape_olx.py --pages 1 --detail-delay 0.5
```

When `data/olx_listings_enriched.csv` exists, `python src/analyze.py` automatically uses it. Opportunity ranking then adds confidence-aware signals:

```text
adjusted_opportunity_score = opportunity_score + feature_bonus - risk_penalty
```

This helps avoid over-ranking incomplete listings with unknown neighborhoods while giving a small boost to useful features such as parking, balcony, terrace, or renovation keywords.

## Dashboard

Run the dashboard:

```bash
streamlit run src/dashboard.py
```

The dashboard opens in Romanian by default and includes an English toggle in the sidebar. It loads all fetched and analyzed listings from `data/olx_listings_enriched.csv`, falling back to `data/olx_listings_raw.csv` when enriched data is not available.

Dashboard capabilities:

- Summary metrics for analyzed opportunities
- Filters by neighborhood, score, and price
- Paginated listing cards, 30 listings per page
- Three-column listing layout for faster scanning
- Detail modal with key property facts, analyst explanation, and animated opportunity gauge
- Direct listing links when URLs are available

## Roadmap

- Improve neighborhood extraction using descriptions
- Add historical price tracking
- Track first-seen date, days on market, and price changes
- Generate deal briefs with estimated fair value and upside
- Add market liquidity analysis
- Add predictive pricing models
