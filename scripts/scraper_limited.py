"""
Stage 1: Scrape silver pendants from rockway.biz
Modified to stop after first 3 in-stock products
Outputs: pipeline/stage1_products.json
"""
import json
import os
import time
from pathlib import Path
from urllib.parse import urlparse
from typing import Optional

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://rockway.biz"
CATALOG_URL = "https://rockway.biz/ua/ukrasheniya/kulony-serebro/"
PAGES = 11
OUTPUT = Path("pipeline/stage1_products.json")
MAX_PRODUCTS = 3  # Stop after 3 in-stock products

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

IN_STOCK_LABELS = {"На складі", "Закінчується"}


def get_page(url: str, retries: int = 3) -> Optional[BeautifulSoup]:
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")
        except Exception as e:
            print(f"  [warn] {url} attempt {attempt+1}: {e}")
            time.sleep(2)
    return None


def extract_id(url: str) -> str:
    """Extract slug from product URL."""
    return urlparse(url).path.strip("/").split("/")[-1]


def scrape_page(page_num: int, current_count: int) -> tuple:
    """Scrape a page and return (products, reached_limit)"""
    if current_count >= MAX_PRODUCTS:
        return [], True
    
    url = CATALOG_URL if page_num == 1 else f"{CATALOG_URL}?page={page_num}"
    print(f"Scraping page {page_num}: {url}")
    soup = get_page(url)
    if not soup:
        print(f"  [error] Failed to load page {page_num}")
        return [], False

    products = []
    cards = soup.select(".product-layout")
    if not cards:
        cards = soup.select(".product-grid .product-layout, .products-list .product-layout")

    print(f"  Found {len(cards)} cards on page {page_num}")

    for card in cards:
        if current_count + len(products) >= MAX_PRODUCTS:
            print(f"  Reached limit of {MAX_PRODUCTS} products")
            return products, True
        
        try:
            # Stock status
            status_el = card.select_one(".stock-status, .product-label, span.label")
            stock_status = status_el.get_text(strip=True) if status_el else ""

            # Also check for out-of-stock label
            label_el = card.select_one(".label-warning, .label-danger, .label-out")
            if label_el:
                label_text = label_el.get_text(strip=True)
                if label_text and label_text not in IN_STOCK_LABELS:
                    stock_status = label_text

            # Try to find in-stock label explicitly
            all_labels = card.select(".label, .badge, .product-label span")
            found_status = ""
            for lbl in all_labels:
                text = lbl.get_text(strip=True)
                if text in IN_STOCK_LABELS:
                    found_status = text
                    break
                elif text:
                    found_status = text

            if found_status:
                stock_status = found_status

            # Filter: only in-stock
            if stock_status and stock_status not in IN_STOCK_LABELS:
                continue

            # Product link and name
            link_el = card.select_one("h4 a, .product-thumb h4 a, .name a")
            if not link_el:
                link_el = card.select_one("a[href*='/ua/']")
            if not link_el:
                continue

            href = link_el.get("href", "")
            if not href.startswith("http"):
                href = BASE_URL + href
            name = link_el.get_text(strip=True)

            # Price
            price_el = card.select_one(".price, .price-new")
            price = price_el.get_text(strip=True) if price_el else ""
            if "\n" in price:
                price = price.split("\n")[0].strip()

            # Image
            img_el = card.select_one("img")
            image_url = ""
            if img_el:
                image_url = img_el.get("src", "") or img_el.get("data-src", "")
                if not image_url.startswith("http"):
                    image_url = BASE_URL + image_url

            product_id = extract_id(href)

            products.append({
                "id": product_id,
                "name": name,
                "price": price,
                "url": href,
                "image_url": image_url,
                "stock_status": stock_status or "На складі",
                "stage1": "done",
            })

        except Exception as e:
            print(f"  [warn] Error parsing card: {e}")

    return products, False


def scrape_all() -> list:
    all_products = []
    
    for page_num in range(1, PAGES + 1):
        page_products, reached_limit = scrape_page(page_num, len(all_products))
        for p in page_products:
            if p["url"] not in [prod["url"] for prod in all_products]:
                all_products.append(p)
        
        if reached_limit:
            break
        
        time.sleep(0.5)

    return all_products[:MAX_PRODUCTS]


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    print(f"Scraping {CATALOG_URL} (max {MAX_PRODUCTS} products)")
    products = scrape_all()
    print(f"\nTotal in-stock products scraped: {len(products)}")

    OUTPUT.write_text(json.dumps(products, ensure_ascii=False, indent=2))
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
