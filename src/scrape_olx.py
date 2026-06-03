import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup

BASE_URL = "https://www.olx.ro/imobiliare/apartamente-garsoniere-de-vanzare/targu-mures/"
HEADERS = {
    "User-Agent": "Mozilla/5.0"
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

def extract_neighborhood(title):
    title = title.lower()

    for n in NEIGHBORHOODS:
        if n in title:
            return n.title()

    return "Unknown"
def scrape_page(page=1):
    url = BASE_URL if page == 1 else f"{BASE_URL}?page={page}"
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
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

def main():
    all_listings = []

    for page in range(1, 15):  # Scrape first 14 pages
        print(f"Scraping page {page}...")
        listings = scrape_page(page)
        all_listings.extend(listings)
        time.sleep(2)

    df = pd.DataFrame(all_listings)
    df.to_csv("data/olx_listings_raw.csv", index=False)

    print(f"Saved {len(df)} listings to data/olx_listings_raw.csv")

if __name__ == "__main__":
    main()