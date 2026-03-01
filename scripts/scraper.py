"""
Stage 1: Scrape silver pendants from rockway.biz
Outputs: pipeline/stage1_products.json

Two-pass approach:
  Pass 1 — catalog pages: id, name, price, url, image_url, stock_status
  Pass 2 — product detail pages: description, images_large, metadata (grouped specs)
"""
import json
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

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

IN_STOCK_LABELS = {"На складі", "Закінчується"}
DEFAULT_GROUP = "Характеристики"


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


# ---------------------------------------------------------------------------
# Pass 1: catalog pages
# ---------------------------------------------------------------------------

def scrape_page(page_num: int) -> list:
    url = CATALOG_URL if page_num == 1 else f"{CATALOG_URL}?page={page_num}"
    print(f"Scraping page {page_num}: {url}")
    soup = get_page(url)
    if not soup:
        print(f"  [error] Failed to load page {page_num}")
        return []

    products = []
    cards = soup.select(".product-layout")
    if not cards:
        cards = soup.select(".product-grid .product-layout, .products-list .product-layout")

    print(f"  Found {len(cards)} cards on page {page_num}")

    for card in cards:
        try:
            # Stock status
            status_el = card.select_one(".stock-status, .product-label, span.label")
            stock_status = status_el.get_text(strip=True) if status_el else ""

            label_el = card.select_one(".label-warning, .label-danger, .label-out")
            if label_el:
                label_text = label_el.get_text(strip=True)
                if label_text and label_text not in IN_STOCK_LABELS:
                    stock_status = label_text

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

            # Thumbnail image (250x250 from catalog card)
            img_el = card.select_one("img")
            image_url = ""
            if img_el:
                image_url = img_el.get("src", "") or img_el.get("data-src", "")
                if not image_url.startswith("http"):
                    image_url = BASE_URL + image_url

            product_id = extract_id(href)
            image_url_large = image_url.replace("-250x250.", "-900x900.") if image_url else ""

            products.append({
                "id": product_id,
                "name": name,
                "price": price,
                "url": href,
                "image_url": image_url,
                "image_url_large": image_url_large,
                "stock_status": stock_status or "На складі",
                "stage1": "done",
            })

        except Exception as e:
            print(f"  [warn] Error parsing card: {e}")

    return products


def scrape_all() -> list:
    all_products = {}

    # Load existing output so we don't re-scrape catalog for already-found products
    if OUTPUT.exists():
        try:
            existing = json.loads(OUTPUT.read_text())
            for p in existing:
                all_products[p["url"]] = p
            print(f"  Loaded {len(all_products)} existing products from {OUTPUT}")
        except Exception:
            pass

    for page_num in range(1, PAGES + 1):
        page_products = scrape_page(page_num)
        for p in page_products:
            if p["url"] not in all_products:
                all_products[p["url"]] = p
        time.sleep(0.5)

    return list(all_products.values())


# ---------------------------------------------------------------------------
# Pass 2: product detail pages
# ---------------------------------------------------------------------------

def _abs_url(href: str) -> str:
    return href if href.startswith("http") else BASE_URL + href


def scrape_product_detail(url: str) -> dict:
    """
    Visit a product page and return:
      description  — plain text from #tab-description
      images_large — list of all full-size image URLs from the gallery
      metadata     — {group_name: {key: value, ...}, ...}
    """
    soup = get_page(url)
    if not soup:
        return {}

    result: dict = {}

    # --- Description ---
    desc_el = soup.select_one("#tab-description")
    if desc_el:
        result["description"] = desc_el.get_text(separator="\n", strip=True)

    # --- Images ---
    images_large = []
    for a in soup.select(".thumbnails a[href]"):
        href = a.get("href", "").strip()
        if href:
            images_large.append(_abs_url(href))
    # Fallback: main product image link
    if not images_large:
        for sel in (".product-image a[href]", "#content a[href*='/image/cache/']"):
            main_a = soup.select_one(sel)
            if main_a:
                href = main_a.get("href", "").strip()
                if href:
                    images_large.append(_abs_url(href))
                break
    result["images_large"] = images_large

    # --- Metadata (grouped specs) ---
    metadata: dict = {}
    current_group = DEFAULT_GROUP

    spec_section = soup.select_one("#tab-specification")
    if spec_section:
        table = spec_section.select_one("table")
        if table:
            # OpenCart table: group header rows have a single <td> or colspan="2"
            for row in table.select("tr"):
                cells = row.select("td")
                if not cells:
                    continue
                first = cells[0]
                is_group_header = (
                    len(cells) == 1
                    or first.get("colspan")
                    or (len(cells) >= 1 and not cells[0].select_one("b") is None and len(cells) == 1)
                )
                if is_group_header and len(cells) == 1:
                    group_name = first.get_text(strip=True)
                    if group_name:
                        current_group = group_name
                elif len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if key:
                        metadata.setdefault(current_group, {})[key] = value
        else:
            # Fallback: definition list <dt>/<dd>
            for dt in spec_section.select("dt"):
                dd = dt.find_next_sibling("dd")
                key = dt.get_text(strip=True)
                value = dd.get_text(strip=True) if dd else ""
                if key:
                    metadata.setdefault(current_group, {})[key] = value

    result["metadata"] = metadata
    return result


def enrich_products(products: list) -> list:
    """
    Pass 2: visit each product detail page that hasn't been enriched yet.
    Saves incrementally after each product so progress is never lost.
    """
    pending = [p for p in products if p.get("stage1_detail") != "done"]
    print(f"\nPass 2: enriching {len(pending)} products (skipping {len(products) - len(pending)} already done)")

    for i, product in enumerate(products):
        if product.get("stage1_detail") == "done":
            continue

        print(f"  [{i+1}/{len(products)}] {product['id']}")
        detail = scrape_product_detail(product["url"])

        if detail:
            product["description"] = detail.get("description", "")
            product["images_large"] = detail.get("images_large", [])
            product["metadata"] = detail.get("metadata", {})
            # Keep image_url_large in sync with first gallery image if available
            if product["images_large"]:
                product["image_url_large"] = product["images_large"][0]
            product["stage1_detail"] = "done"
        else:
            print(f"    [warn] Could not fetch detail for {product['url']}")

        # Save after every product so a crash doesn't lose progress
        OUTPUT.write_text(json.dumps(products, ensure_ascii=False, indent=2))
        time.sleep(0.3)

    return products


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None,
                        help="Stop after N in-stock products (for testing)")
    args = parser.parse_args()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    print(f"=== Pass 1: catalog scrape ({PAGES} pages) ===")
    products = scrape_all()

    if args.limit:
        products = products[:args.limit]
        print(f"  Limiting to first {args.limit} products")

    print(f"Total in-stock products: {len(products)}")
    OUTPUT.write_text(json.dumps(products, ensure_ascii=False, indent=2))

    print(f"\n=== Pass 2: product detail scrape ===")
    products = enrich_products(products)

    done = sum(1 for p in products if p.get("stage1_detail") == "done")
    print(f"\nDone. {done}/{len(products)} products fully enriched.")
    print(f"Saved to {OUTPUT}")


if __name__ == "__main__":
    main()
