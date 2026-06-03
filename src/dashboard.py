from pathlib import Path
from html import escape

import pandas as pd
import streamlit as st

RAW_DATA_PATH = Path("data/olx_listings_raw.csv")
ENRICHED_DATA_PATH = Path("data/olx_listings_enriched.csv")
PAGE_SIZE = 30


TEXT = {
    "ro": {
        "app_title": "Mures Real Estate Intelligence",
        "language": "Limba",
        "english": "English",
        "romanian": "Romana",
        "missing_report": "Nu am gasit date analizabile. Ruleaza mai intai scraperul.",
        "summary": "Rezumat",
        "listings": "Listari",
        "neighborhood": "Cartier",
        "all": "Toate",
        "min_score": "Scor minim",
        "max_price": "Pret maxim",
        "total": "Oportunitati",
        "avg_score": "Scor mediu",
        "avg_discount": "Discount mediu",
        "avg_confidence": "Incredere medie",
        "price": "Pret",
        "surface": "Suprafata",
        "price_m2": "EUR/mp",
        "score": "Scor",
        "adjusted_score": "Scor ajustat",
        "confidence": "Incredere",
        "seller": "Vanzator",
        "floor": "Etaj",
        "year_built": "An constructie",
        "features": "Dotari",
        "parking": "Parcare",
        "balcony": "Balcon",
        "terrace": "Terasa",
        "renovated": "Renovat",
        "details": "Detalii",
        "explanation": "Explicatie",
        "open_listing": "Deschide listarea",
        "no_results": "Nu exista listari pentru filtrele curente.",
        "unknown": "Necunoscut",
        "below_avg": "sub media cartierului",
        "risk_unknown": "Cartierul este necunoscut, deci scorul trebuie verificat manual.",
        "risk_low_conf": "Datele sunt incomplete, iar increderea este redusa.",
        "feature_note": "Are semnale pozitive in descriere",
        "gauge_title": "Scor oportunitate",
        "neighborhood_avg": "Media cartierului",
        "discount": "Discount",
        "market_gap": "Diferenta fata de piata",
        "positive_signals": "Semnale pozitive",
        "risk_signals": "Semnale de verificat",
        "no_positive_signals": "Nu au fost gasite semnale pozitive clare.",
        "no_risk_signals": "Nu au fost gasite riscuri majore in datele disponibile.",
        "unknown_neighborhood": "Cartier necunoscut",
        "low_confidence": "Incredere redusa",
        "page": "Pagina",
        "next": "Urmatoarea",
        "previous": "Inapoi",
        "showing": "Afisare",
        "of": "din",
    },
    "en": {
        "app_title": "Mures Real Estate Intelligence",
        "language": "Language",
        "english": "English",
        "romanian": "Romanian",
        "missing_report": "Could not find analyzable data. Run the scraper first.",
        "summary": "Summary",
        "listings": "Listings",
        "neighborhood": "Neighborhood",
        "all": "All",
        "min_score": "Minimum score",
        "max_price": "Maximum price",
        "total": "Opportunities",
        "avg_score": "Average score",
        "avg_discount": "Average discount",
        "avg_confidence": "Average confidence",
        "price": "Price",
        "surface": "Surface",
        "price_m2": "EUR/sqm",
        "score": "Score",
        "adjusted_score": "Adjusted score",
        "confidence": "Confidence",
        "seller": "Seller",
        "floor": "Floor",
        "year_built": "Year built",
        "features": "Features",
        "parking": "Parking",
        "balcony": "Balcony",
        "terrace": "Terrace",
        "renovated": "Renovated",
        "details": "Details",
        "explanation": "Explanation",
        "open_listing": "Open listing",
        "no_results": "No listings match the current filters.",
        "unknown": "Unknown",
        "below_avg": "below the neighborhood average",
        "risk_unknown": "The neighborhood is unknown, so the score needs manual validation.",
        "risk_low_conf": "The listing data is incomplete and confidence is low.",
        "feature_note": "Positive signals were found in the description",
        "gauge_title": "Opportunity score",
        "neighborhood_avg": "Neighborhood average",
        "discount": "Discount",
        "market_gap": "Market difference",
        "positive_signals": "Positive signals",
        "risk_signals": "Signals to verify",
        "no_positive_signals": "No clear positive signals were found.",
        "no_risk_signals": "No major risks were found in the available data.",
        "unknown_neighborhood": "Unknown neighborhood",
        "low_confidence": "Low confidence",
        "page": "Page",
        "next": "Next",
        "previous": "Previous",
        "showing": "Showing",
        "of": "of",
    }
}


def tr(key):
    return TEXT[st.session_state.language][key]


def money(value):
    if pd.isna(value):
        return "-"

    return f"EUR {value:,.0f}"


def number(value, decimals=2):
    if pd.isna(value):
        return "-"

    return f"{value:,.{decimals}f}"


def percent(value):
    if pd.isna(value):
        return "-"

    return f"{value:.0%}"


def as_bool(value):
    if isinstance(value, bool):
        return value

    return str(value).lower() in ["true", "1", "yes"]


def get_score_column(df):
    if "adjusted_opportunity_score" in df.columns:
        return "adjusted_opportunity_score"

    return "opportunity_score"


def clean_value(value, fallback="-"):
    if pd.isna(value):
        return fallback

    return value


@st.cache_data
def load_data():
    data_path = ENRICHED_DATA_PATH if ENRICHED_DATA_PATH.exists() else RAW_DATA_PATH
    df = pd.read_csv(data_path)

    for column in ["price_eur", "surface_m2", "data_confidence"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    if "neighborhood" not in df.columns:
        df["neighborhood"] = "Unknown"
    df["neighborhood"] = df["neighborhood"].fillna("Unknown")

    df = df.dropna(subset=["price_eur", "surface_m2"])
    df = df[
        (df["surface_m2"] >= 20) &
        (df["surface_m2"] <= 300) &
        (df["price_eur"] >= 10000) &
        (df["price_eur"] <= 1000000)
    ].copy()

    df["price_per_m2"] = df["price_eur"] / df["surface_m2"]
    df["neighborhood_avg_price_per_m2"] = df.groupby(
        "neighborhood"
    )["price_per_m2"].transform("mean")
    df["opportunity_score"] = (
        df["neighborhood_avg_price_per_m2"] /
        df["price_per_m2"]
    )

    if "data_confidence" in df.columns:
        feature_columns = [
            "has_parking",
            "has_balcony",
            "has_terrace",
            "is_renovated"
        ]
        feature_bonus = pd.Series(0.0, index=df.index)
        for column in feature_columns:
            if column in df.columns:
                feature_bonus += (
                    df[column]
                    .fillna(False)
                    .astype(str)
                    .str.lower()
                    .isin(["true", "1", "yes"])
                    .astype(float) * 0.03
                )

        df["feature_bonus"] = feature_bonus
        df["risk_penalty"] = (
            (df["neighborhood"] == "Unknown").astype(float) * 0.15 +
            (1 - df["data_confidence"].fillna(0.35)) * 0.2
        )
        df["adjusted_opportunity_score"] = (
            df["opportunity_score"] +
            df["feature_bonus"] -
            df["risk_penalty"]
        )

    score_column = get_score_column(df)
    df = df.sort_values(score_column, ascending=False).reset_index(drop=True)

    return df


def discount_from_average(row):
    avg_price = row.get("neighborhood_avg_price_per_m2")
    price = row.get("price_per_m2")

    if pd.isna(avg_price) or pd.isna(price) or avg_price == 0:
        return None

    return max((avg_price - price) / avg_price, 0)


def difference_vs_market(row):
    avg_price = row.get("neighborhood_avg_price_per_m2")
    price = row.get("price_per_m2")

    if pd.isna(avg_price) or pd.isna(price):
        return "-"

    return f"{avg_price - price:,.0f} EUR/mp"


def positive_signals(row):
    signal_map = {
        "has_parking": tr("parking"),
        "has_balcony": tr("balcony"),
        "has_terrace": tr("terrace"),
        "is_renovated": tr("renovated"),
    }

    return [
        label for column, label in signal_map.items()
        if as_bool(row.get(column, False))
    ]


def risk_signals(row):
    signals = []

    if row.get("neighborhood") == "Unknown":
        signals.append(tr("unknown_neighborhood"))

    confidence = row.get("data_confidence")
    if not pd.isna(confidence) and confidence < 0.7:
        signals.append(tr("low_confidence"))

    return signals


def opportunity_explanation(row):
    discount = discount_from_average(row)
    parts = []

    if discount is not None:
        parts.append(
            f"{percent(discount)} {tr('below_avg')}"
        )

    features = [
        tr("parking") if as_bool(row.get("has_parking", False)) else None,
        tr("balcony") if as_bool(row.get("has_balcony", False)) else None,
        tr("terrace") if as_bool(row.get("has_terrace", False)) else None,
        tr("renovated") if as_bool(row.get("is_renovated", False)) else None,
    ]
    features = [feature for feature in features if feature]

    if features:
        parts.append(f"{tr('feature_note')}: {', '.join(features)}.")

    if row.get("neighborhood") == "Unknown":
        parts.append(tr("risk_unknown"))

    confidence = row.get("data_confidence")
    if not pd.isna(confidence) and confidence < 0.7:
        parts.append(tr("risk_low_conf"))

    if not parts:
        parts.append(f"{tr('score')}: {number(row.get('opportunity_score'), 3)}.")

    return " ".join(parts)


def render_gauge(score, title):
    value = max(min(float(score), 2.0), 0.0)
    angle = -90 + (value / 2.0 * 180)

    st.markdown(
        (
            "<div class='gauge-card'>"
            "<div class='gauge-wrap'>"
            "<div class='gauge-arc'></div>"
            f"<div class='gauge-needle' style='--needle-angle: {angle:.1f}deg;'></div>"
            "<div class='gauge-pin'></div>"
            "</div>"
            f"<div class='gauge-value'>{escape(number(score, 3))}</div>"
            f"<div class='gauge-label'>{escape(str(title))}</div>"
            "</div>"
        ),
        unsafe_allow_html=True
    )


def inject_style():
    st.markdown(
        """
        <style>
        :root {
            color-scheme: light;
        }
        .stApp {
            background: #f8fafc;
            color: #111827;
        }
        section[data-testid="stSidebar"] {
            background: #ffffff;
            border-right: 1px solid #e5e7eb;
        }
        h1, h2, h3, h4, h5, h6, p, label, span, div {
            color: #111827;
        }
        .block-container {
            max-width: 1500px;
            padding-left: 1.25rem;
            padding-right: 1.25rem;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }
        h1 {
            font-size: 2rem;
            line-height: 1.2;
            margin-bottom: 0.75rem;
            letter-spacing: 0;
        }
        h2, h3 {
            letter-spacing: 0;
        }
        div[data-testid="stVerticalBlock"] {
            gap: 0.75rem;
        }
        .metric-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 14px;
            padding: 16px 18px;
            min-height: 96px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
        }
        .metric-label {
            color: #6b7280;
            font-size: 0.82rem;
            font-weight: 600;
            margin-bottom: 8px;
        }
        .metric-value {
            color: #111827;
            font-size: 1.45rem;
            line-height: 1.2;
            font-weight: 700;
            overflow-wrap: anywhere;
        }
        .listing-row {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 14px;
            padding: 16px 18px;
            min-height: 190px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .listing-title {
            color: #111827;
            font-size: 1rem;
            font-weight: 700;
            line-height: 1.35;
            margin-bottom: 10px;
            min-height: 54px;
        }
        .listing-meta {
            color: #4b5563;
            font-size: 0.92rem;
            line-height: 1.55;
            margin-bottom: 14px;
        }
        .score-pill {
            display: inline-block;
            padding: 2px 9px;
            border-radius: 999px;
            background: #dbeafe;
            color: #1d4ed8;
            font-weight: 700;
            white-space: nowrap;
        }
        .feature-chip {
            display: inline-block;
            padding: 5px 10px;
            margin: 0 6px 6px 0;
            border: 1px solid #bfdbfe;
            border-radius: 999px;
            color: #1e3a8a;
            background: #eff6ff;
            font-size: 0.88rem;
            font-weight: 600;
        }
        .summary-gap {
            height: 4px;
        }
        .card-button-gap {
            height: 8px;
        }
        .pagination-meta {
            color: #6b7280;
            font-size: 0.92rem;
            padding-top: 10px;
        }
        .gauge-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 14px;
            padding: 16px 18px 18px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            text-align: center;
            margin-bottom: 16px;
            animation: gaugeFadeIn 260ms ease-out both;
        }
        .gauge-wrap {
            position: relative;
            width: min(280px, 100%);
            height: 150px;
            margin: 2px auto 0;
            overflow: hidden;
        }
        .gauge-arc {
            position: absolute;
            left: 50%;
            bottom: 0;
            width: 260px;
            height: 130px;
            transform: translateX(-50%);
            border-radius: 260px 260px 0 0;
            background:
                conic-gradient(
                    from 270deg at 50% 100%,
                    #d97706 0deg 54deg,
                    #2563eb 54deg 126deg,
                    #0f766e 126deg 180deg,
                    transparent 180deg
                );
        }
        .gauge-arc::after {
            content: "";
            position: absolute;
            left: 50%;
            bottom: 0;
            width: 188px;
            height: 94px;
            transform: translateX(-50%);
            border-radius: 188px 188px 0 0;
            background: #ffffff;
        }
        .gauge-needle {
            position: absolute;
            left: 50%;
            bottom: 0;
            width: 3px;
            height: 104px;
            background: #111827;
            border-radius: 999px;
            transform-origin: bottom center;
            transform: translateX(-50%) rotate(-90deg);
            animation: needleSweep 760ms cubic-bezier(.2, .8, .2, 1) forwards;
        }
        .gauge-pin {
            position: absolute;
            left: 50%;
            bottom: -8px;
            width: 20px;
            height: 20px;
            transform: translateX(-50%);
            border-radius: 999px;
            background: #111827;
            border: 4px solid #ffffff;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.2);
        }
        .gauge-value {
            color: #111827;
            font-size: 1.7rem;
            line-height: 1.1;
            font-weight: 800;
            margin-top: -6px;
        }
        .gauge-label {
            color: #6b7280;
            font-size: 0.86rem;
            font-weight: 700;
            margin-top: 4px;
        }
        @keyframes needleSweep {
            from {
                transform: translateX(-50%) rotate(-90deg);
            }
            to {
                transform: translateX(-50%) rotate(var(--needle-angle));
            }
        }
        @keyframes gaugeFadeIn {
            from {
                opacity: 0;
                transform: translateY(4px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        .detail-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin: 0 0 16px;
        }
        .detail-grid.cols-1 {
            grid-template-columns: 1fr;
        }
        .detail-grid.cols-2 {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .detail-grid.cols-3 {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
        .detail-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 14px;
            padding: 16px 18px;
            min-height: 86px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
        }
        .detail-label {
            color: #6b7280;
            font-size: 0.76rem;
            font-weight: 700;
            margin-bottom: 7px;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }
        .detail-value {
            color: #111827;
            font-size: 1.02rem;
            line-height: 1.35;
            font-weight: 700;
            overflow-wrap: anywhere;
        }
        .panel-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            margin-bottom: 16px;
        }
        .panel-title {
            color: #111827;
            font-size: 0.95rem;
            font-weight: 750;
            margin-bottom: 10px;
        }
        .gauge-panel {
            padding: 10px 0 0;
        }
        .explanation-box {
            background: #eff6ff;
            border-left: 4px solid #2563eb;
            border-radius: 14px;
            padding: 16px 18px;
            margin: 0 0 16px;
            color: #1f2937;
            line-height: 1.6;
            font-size: 0.98rem;
        }
        .signal-list {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 8px;
        }
        .signal-chip {
            display: inline-flex;
            align-items: center;
            border-radius: 999px;
            padding: 6px 10px;
            font-size: 0.88rem;
            font-weight: 700;
            line-height: 1.2;
            border: 1px solid #ccfbf1;
            color: #0f766e;
            background: #f0fdfa;
        }
        .signal-chip.warning {
            border-color: #fed7aa;
            color: #d97706;
            background: #fffbeb;
        }
        .stButton > button,
        .stLinkButton > a {
            border-radius: 7px;
            min-height: 40px;
            font-weight: 650;
            white-space: nowrap;
        }
        .stButton > button svg,
        .stLinkButton > a svg {
            width: 1rem;
            height: 1rem;
            flex: 0 0 auto;
        }
        div[data-testid="stDialog"] {
            color: #111827;
        }
        div[data-testid="stDialog"] div[role="dialog"] {
            background: #ffffff;
            color: #111827;
            border-radius: 16px;
            width: min(94vw, 1120px);
            max-width: 1120px;
        }
        div[data-testid="stDialog"] div[role="dialog"] > div {
            padding: 1.25rem 1.5rem 1.5rem;
        }
        div[data-testid="stDialog"] h2 {
            color: #111827;
            font-size: 1.18rem;
            line-height: 1.35;
            letter-spacing: 0;
        }
        div[data-testid="stImage"],
        div[data-testid="stPyplot"] {
            display: flex;
            justify-content: center;
        }
        @media (max-width: 900px) {
            .block-container {
                padding-left: 0.75rem;
                padding-right: 0.75rem;
            }
            .detail-grid,
            .detail-grid.cols-2,
            .detail-grid.cols-3 {
                grid-template-columns: 1fr;
            }
        }
        </style>
        """,
        unsafe_allow_html=True
    )


def render_metric_card(column, label, value):
    column.markdown(
        (
            "<div class='metric-card'>"
            f"<div class='metric-label'>{escape(str(label))}</div>"
            f"<div class='metric-value'>{escape(str(value))}</div>"
            "</div>"
        ),
        unsafe_allow_html=True
    )


def render_detail_cards(items, columns=3):
    cards = []
    for label, value in items:
        cards.append(
            (
                "<div class='detail-card'>"
                f"<div class='detail-label'>{escape(str(label))}</div>"
                f"<div class='detail-value'>{escape(str(value))}</div>"
                "</div>"
            )
        )

    st.markdown(
        f"<div class='detail-grid cols-{columns}'>{''.join(cards)}</div>",
        unsafe_allow_html=True
    )


def render_panel(title, body_html):
    st.markdown(
        (
            "<div class='panel-card'>"
            f"<div class='panel-title'>{escape(str(title))}</div>"
            f"{body_html}"
            "</div>"
        ),
        unsafe_allow_html=True
    )


def render_explanation_box(text):
    st.markdown(
        f"<div class='explanation-box'>{escape(str(text))}</div>",
        unsafe_allow_html=True
    )


def render_signal_panel(title, signals, warning=False):
    if not signals:
        empty_text = tr("no_risk_signals") if warning else tr("no_positive_signals")
        signals = [empty_text]

    chip_class = "signal-chip warning" if warning else "signal-chip"
    chips = "".join(
        f"<span class='{chip_class}'>{escape(str(signal))}</span>"
        for signal in signals
    )
    render_panel(title, f"<div class='signal-list'>{chips}</div>")


def render_summary(df, score_column):
    discounts = df.apply(discount_from_average, axis=1).dropna()

    col1, col2, col3, col4 = st.columns(4)
    render_metric_card(col1, tr("total"), len(df))
    render_metric_card(col2, tr("avg_score"), number(df[score_column].mean(), 3))
    render_metric_card(
        col3,
        tr("avg_discount"),
        percent(discounts.mean()) if len(discounts) else "-"
    )

    if "data_confidence" in df.columns:
        render_metric_card(col4, tr("avg_confidence"), percent(df["data_confidence"].mean()))
    else:
        render_metric_card(col4, tr("avg_confidence"), "-")


def render_filters(df, score_column):
    neighborhoods = [tr("all")] + sorted(
        value for value in df["neighborhood"].dropna().unique()
    )

    with st.container(border=True):
        col1, col2, col3 = st.columns([1.2, 1, 1])
        neighborhood = col1.selectbox(tr("neighborhood"), neighborhoods)
        min_available_score = float(df[score_column].min())
        max_available_score = float(df[score_column].max())
        if min_available_score == max_available_score:
            min_score = min_available_score
            render_metric_card(col2, tr("min_score"), number(min_score, 3))
        else:
            min_score = col2.slider(
                tr("min_score"),
                min_value=min_available_score,
                max_value=max_available_score,
                value=min_available_score,
                step=0.01
            )
        max_price = col3.slider(
            tr("max_price"),
            min_value=int(df["price_eur"].min()),
            max_value=int(df["price_eur"].max()),
            value=int(df["price_eur"].max()),
            step=1000
        )

    filtered = df[
        (df[score_column] >= min_score) &
        (df["price_eur"] <= max_price)
    ]

    if neighborhood != tr("all"):
        filtered = filtered[filtered["neighborhood"] == neighborhood]

    return filtered


def listing_dialog(row, score_column):
    @st.dialog(row["title"], width="large")
    def show_dialog():
        left_col, right_col = st.columns([0.95, 1.25], gap="large")

        with left_col:
            render_gauge(row[score_column], tr("gauge_title"))
            st.markdown(f"**{tr('explanation')}**")
            render_explanation_box(opportunity_explanation(row))

        with right_col:
            render_detail_cards([
                (tr("price"), money(row.get("price_eur"))),
                (tr("surface"), f"{number(row.get('surface_m2'), 1)} mp"),
                (tr("price_m2"), number(row.get("price_per_m2"), 2)),
                (tr("neighborhood"), clean_value(row.get("neighborhood"), tr("unknown"))),
                (tr("neighborhood_avg"), number(row.get("neighborhood_avg_price_per_m2"), 2)),
                (tr("market_gap"), difference_vs_market(row)),
            ], columns=2)

            score_items = [
                (tr("score"), number(row.get("opportunity_score"), 3)),
            ]
            if "adjusted_opportunity_score" in row.index:
                score_items.append((
                    tr("adjusted_score"),
                    number(row.get("adjusted_opportunity_score"), 3)
                ))
            if "data_confidence" in row.index:
                score_items.append((tr("confidence"), percent(row.get("data_confidence"))))

            render_detail_cards(score_items, columns=3)

        st.markdown(f"**{tr('details')}**")
        render_detail_cards([
            (tr("seller"), clean_value(row.get("seller_type"), tr("unknown"))),
            (tr("floor"), clean_value(row.get("floor"), tr("unknown"))),
            (tr("year_built"), clean_value(row.get("year_built"), tr("unknown"))),
        ])

        signal_col, risk_col = st.columns(2, gap="large")
        with signal_col:
            render_signal_panel(
                tr("positive_signals"),
                positive_signals(row)
            )
        with risk_col:
            render_signal_panel(
                tr("risk_signals"),
                risk_signals(row),
                warning=True
            )

        if "url" in row.index and isinstance(row.get("url"), str):
            st.link_button(tr("open_listing"), row["url"])

    show_dialog()


def render_listings(df, score_column):
    st.subheader(tr("listings"))

    if df.empty:
        st.info(tr("no_results"))
        return

    total_pages = max((len(df) - 1) // PAGE_SIZE + 1, 1)
    st.session_state.listings_page = min(
        st.session_state.get("listings_page", 1),
        total_pages
    )

    start_index = (st.session_state.listings_page - 1) * PAGE_SIZE
    end_index = start_index + PAGE_SIZE
    page_df = df.iloc[start_index:end_index]

    top_left, top_mid, top_right = st.columns([1, 1, 1])
    with top_left:
        st.markdown(
            (
                "<div class='pagination-meta'>"
                f"{tr('showing')} {start_index + 1}-{min(end_index, len(df))} "
                f"{tr('of')} {len(df)}"
                "</div>"
            ),
            unsafe_allow_html=True
        )
    with top_mid:
        st.markdown(
            (
                "<div class='pagination-meta' style='text-align:center;'>"
                f"{tr('page')} {st.session_state.listings_page} / {total_pages}"
                "</div>"
            ),
            unsafe_allow_html=True
        )
    with top_right:
        nav_prev, nav_next = st.columns(2)
        if nav_prev.button(
            tr("previous"),
            disabled=st.session_state.listings_page <= 1,
            width="stretch"
        ):
            st.session_state.listings_page -= 1
            st.rerun()
        if nav_next.button(
            tr("next"),
            disabled=st.session_state.listings_page >= total_pages,
            width="stretch"
        ):
            st.session_state.listings_page += 1
            st.rerun()

    for row_start in range(0, len(page_df), 3):
        columns = st.columns(3)
        for column, (_, row) in zip(columns, page_df.iloc[row_start:row_start + 3].iterrows()):
            with column:
                render_listing_card(row, score_column)


def render_listing_card(row, score_column):
    title = escape(str(row["title"]))
    neighborhood = escape(str(row.get("neighborhood", tr("unknown"))))
    score = number(row.get(score_column), 3)
    price = money(row.get("price_eur"))
    surface = f"{number(row.get('surface_m2'), 1)} mp"
    price_m2 = f"{number(row.get('price_per_m2'), 2)} EUR/mp"
    confidence = row.get("data_confidence")
    confidence_text = (
        f" · {tr('confidence')}: {percent(confidence)}"
        if "data_confidence" in row.index and not pd.isna(confidence)
        else ""
    )

    st.markdown(
        (
            "<div class='listing-row'>"
            "<div>"
            f"<div class='listing-title'>{title}</div>"
            "<div class='listing-meta'>"
            f"{neighborhood}<br>{price} · {surface}<br>{price_m2}"
            f"{escape(confidence_text)}"
            "</div>"
            "</div>"
            f"<div><span class='score-pill'>{score}</span></div>"
            "</div>"
        ),
        unsafe_allow_html=True
    )
    st.markdown("<div class='card-button-gap'></div>", unsafe_allow_html=True)
    if st.button(
        tr("details"),
        key=f"details-{int(row.name)}",
        width="stretch"
    ):
        listing_dialog(row, score_column)


def main():
    st.set_page_config(
        page_title="Mures Real Estate Intelligence",
        layout="wide",
        initial_sidebar_state="collapsed"
    )
    st.session_state.setdefault("language", "ro")
    inject_style()

    use_english = st.sidebar.toggle("English", value=False)
    st.session_state.language = "en" if use_english else "ro"

    st.title(tr("app_title"))

    if not ENRICHED_DATA_PATH.exists() and not RAW_DATA_PATH.exists():
        st.warning(tr("missing_report"))
        return

    df = load_data()
    score_column = get_score_column(df)

    st.subheader(tr("summary"))
    render_summary(df, score_column)
    st.markdown("<div class='summary-gap'></div>", unsafe_allow_html=True)

    filtered_df = render_filters(df, score_column)
    render_listings(filtered_df, score_column)


if __name__ == "__main__":
    main()
