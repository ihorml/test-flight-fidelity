# /run-parse

Run Stage 1 only: scrape silver pendants from rockway.biz.

## Action

Spawn the `parser-agent` which will:
1. Run `python scripts/scraper.py`
2. Report how many products were scraped and saved to `pipeline/stage1_products.json`

## Expected output
- `pipeline/stage1_products.json` containing 100+ in-stock products
- Each product has: id, name, price, url, image_url, stock_status, stage1="done"
