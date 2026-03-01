# /run-pipeline

Run the full Rockway → Etsy pipeline (all 3 stages) sequentially.

## Steps

1. **Stage 1 — Scrape**: Spawn the `parser-agent` to run `python scripts/scraper.py`.
   Wait for completion and confirm `pipeline/stage1_products.json` was created.

2. **Stage 2 — Transform**: Spawn the `transformer-agent` to run `python scripts/transform.py`.
   Wait for completion and confirm `pipeline/stage2_products.json` and watermarked images exist.

3. **Stage 3 — Publish**: Spawn the `publisher-agent` to publish all pending products to Etsy as drafts.
   The agent handles resume logic automatically.

## Output
After all stages complete, print a summary:
```
Stage 1: N products scraped
Stage 2: N images watermarked (N failed)
Stage 3: N listings created as drafts (N failed)
```
