import argparse
import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from pathlib import Path

BASE_URL = "https://www.olx.ro/imobiliare/apartamente-garsoniere-de-vanzare/targu-mures/"
HEADERS = {
    "User-Agent": "Mozilla/5.0"
}
RAW_DATA_PATH = Path("data/olx_listings_raw.csv")
ENRICHED_DATA_PATH = Path("data/olx_listings_enriched.csv")
DEFAULT_PAGES = 14
REQUEST_TIMEOUT = 15
DETAIL_TEXT_LIMIT = 1200


FEATURE_KEYWORDS = {
    "has_parking": [
        "parcare",
        "loc de parcare",
        "garaj"
    ],
    "has_balcony": [
        "balcon",
        "logie"
    ],
    "has_terrace": [
        "terasa",
        "terasă"
    ],
    "is_renovated": [
        "renovat",
        "renovata",
        "renovată",
        "modernizat",
        "modernizata",
        "modernizată"
    ]
}

def extract_price(text):
    text = text.replace(" ", "").replace(".", "")
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None

def extract_surface(title):
    title = title.lower()

    match = re.search(r'(\d+[.,]?\d*)\s*(mp|m²|m2)', title)

    if match:
        return float(match.group(1).replace(",", "."))

    return None

def extract_rooms(title):
    title = title.lower()
    match = re.search(r"(\d+)\s?(camere|camera|cam)", title)
    return int(match.group(1)) if match else None

NEIGHBORHOODS = [
    "tudor",
    "unirii",
    "7 noiembrie",
    "dambu",
    "cornisa",
    "centru",
    "mureseni",
    "budai",
    "aleza carpati",
    "carpati"
]

def extract_neighborhood(text):
    text = text.lower()

    for n in NEIGHBORHOODS:
        if n in text:
            return n.title()

    return "Unknown"


def normalize_text(text):
    return re.sub(r"\s+", " ", text).strip()


def get_page_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def extract_description(soup):
    selectors = [
        '[data-cy="ad_description"]',
        '[data-testid="ad-description"]',
        'div[data-testid="description"]',
        "section"
    ]

    for selector in selectors:
        tag = soup.select_one(selector)
        if tag:
            description = normalize_text(tag.get_text(" ", strip=True))
            if description:
                return description[:DETAIL_TEXT_LIMIT]

    return None


def extract_field_value(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return normalize_text(match.group(1))

    return None


def extract_floor(text):
    value = extract_field_value(text, [
        r"(?:etaj|etajul)\s*[:\-]?\s*([0-9]{1,2}\s*/\s*[0-9]{1,2})",
        r"(?:etaj|etajul)\s*[:\-]?\s*([0-9]{1,2})",
        r"\b(parter)\b",
        r"\b(demisol)\b",
        r"\b(mansarda|mansardă)\b"
    ])

    return value.title() if value else None


def extract_year_built(text):
    match = re.search(
        r"(?:an(?:ul)? constructiei|an constructie|construit(?:a|ă)? in|"
        r"construcție|constructie)\D*((?:19|20)\d{2})",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    return None


def extract_seller_type(text):
    text = text.lower()

    agency_keywords = [
        "agentie",
        "agenție",
        "imobiliare",
        "consultant imobiliar",
        "comision"
    ]
    private_keywords = [
        "proprietar",
        "persoana fizica",
        "persoană fizică",
        "fara agentie",
        "fără agenție",
        "fara comision",
        "fără comision"
    ]

    if any(keyword in text for keyword in private_keywords):
        return "Private"

    if any(keyword in text for keyword in agency_keywords):
        return "Agency"

    return "Unknown"


def extract_features(text):
    text = text.lower()

    return {
        feature: any(keyword in text for keyword in keywords)
        for feature, keywords in FEATURE_KEYWORDS.items()
    }


def calculate_data_confidence(listing):
    score = 0.35

    if listing.get("neighborhood") != "Unknown":
        score += 0.2
    if listing.get("description"):
        score += 0.15
    if listing.get("floor"):
        score += 0.1
    if listing.get("year_built"):
        score += 0.1
    if listing.get("seller_type") != "Unknown":
        score += 0.1

    return round(min(score, 1.0), 2)


def scrape_listing_details(url):
    if not url:
        return {}

    soup = get_page_soup(url)
    description = extract_description(soup)
    page_text = normalize_text(soup.get_text(" ", strip=True))
    searchable_text = normalize_text(" ".join(
        text for text in [description, page_text] if text
    ))

    details = {
        "description": description,
        "floor": extract_floor(searchable_text),
        "year_built": extract_year_built(searchable_text),
        "seller_type": extract_seller_type(searchable_text)
    }
    details.update(extract_features(searchable_text))

    return details


def enrich_listing(listing):
    try:
        details = scrape_listing_details(listing.get("url"))
    except requests.RequestException as error:
        print(f"Could not enrich listing: {listing.get('url')} ({error})")
        details = {}

    enriched_listing = {
        **listing,
        **details
    }
    detail_text = " ".join(
        str(value)
        for value in [
            enriched_listing.get("title"),
            enriched_listing.get("description")
        ]
        if value
    )

    if enriched_listing.get("neighborhood") == "Unknown":
        enriched_listing["neighborhood"] = extract_neighborhood(detail_text)

    for feature in FEATURE_KEYWORDS:
        enriched_listing.setdefault(feature, False)

    enriched_listing.setdefault("description", None)
    enriched_listing.setdefault("floor", None)
    enriched_listing.setdefault("year_built", None)
    enriched_listing.setdefault("seller_type", "Unknown")
    enriched_listing["data_confidence"] = calculate_data_confidence(
        enriched_listing
    )

    return enriched_listing


def scrape_page(page=1):
    url = BASE_URL if page == 1 else f"{BASE_URL}?page={page}"
    soup = get_page_soup(url)
    cards = soup.select('[data-cy="l-card"]')

    listings = []

    for card in cards:
        title_tag = card.select_one("h4")
        price_tag = card.select_one('[data-testid="ad-price"]')
        link_tag = card.select_one("a")

        if not title_tag or not price_tag or not link_tag:
            continue

        title = title_tag.get_text(strip=True)
        price_text = price_tag.get_text(strip=True)
        link = link_tag.get("href")

        if link and link.startswith("/"):
            link = "https://www.olx.ro" + link

        price = extract_price(price_text)
        surface = extract_surface(title)
        rooms = extract_rooms(title)

        listings.append({
            "title": title,
            "price_eur": price,
            "surface_m2": surface,
            "rooms": rooms,
            "neighborhood": extract_neighborhood(title),
            "url": link
        })

    return listings


def scrape_search_results(pages=DEFAULT_PAGES, delay=2):
    all_listings = []

    for page in range(1, pages + 1):
        print(f"Scraping page {page}...")
        listings = scrape_page(page)
        all_listings.extend(listings)
        time.sleep(delay)

    return all_listings


def enrich_listings(listings, delay=1):
    enriched_listings = []

    for index, listing in enumerate(listings, start=1):
        print(f"Enriching listing {index}/{len(listings)}...")
        enriched_listings.append(enrich_listing(listing))
        time.sleep(delay)

    return enriched_listings


def parse_args():
    parser = argparse.ArgumentParser(
        description="Scrape and enrich Targu Mures real estate listings."
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=DEFAULT_PAGES,
        help=f"Number of search result pages to scrape. Default: {DEFAULT_PAGES}"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=2,
        help="Delay between search result page requests. Default: 2 seconds"
    )
    parser.add_argument(
        "--detail-delay",
        type=float,
        default=1,
        help="Delay between detail page requests. Default: 1 second"
    )
    parser.add_argument(
        "--skip-enrichment",
        action="store_true",
        help="Only save raw search result data."
    )

    return parser.parse_args()


def main():
    args = parse_args()
    RAW_DATA_PATH.parent.mkdir(exist_ok=True)

    all_listings = scrape_search_results(
        pages=args.pages,
        delay=args.delay
    )

    df = pd.DataFrame(all_listings)
    df.to_csv(RAW_DATA_PATH, index=False)

    print(f"Saved {len(df)} listings to {RAW_DATA_PATH}")

    if args.skip_enrichment:
        return

    enriched_listings = enrich_listings(
        all_listings,
        delay=args.detail_delay
    )
    enriched_df = pd.DataFrame(enriched_listings)
    enriched_df.to_csv(ENRICHED_DATA_PATH, index=False)

    print(f"Saved {len(enriched_df)} enriched listings to {ENRICHED_DATA_PATH}")

if __name__ == "__main__":
    main()
