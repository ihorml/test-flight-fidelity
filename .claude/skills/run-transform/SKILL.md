# /run-transform

Run Stage 2: download + watermark images, then enrich products with English title, description, and USD price.

## Prerequisites
- `pipeline/stage1_products.json` must exist (run `/run-parse` first)
- Pillow must be installed: `pip install Pillow`

## Action

Spawn the `transformer-agent` which will run **both parts**:

**Part 1 — Image watermarking:**
1. Run `python scripts/transform.py`
2. Report image success/failure counts

**Part 2 — Text enrichment:**
After the script completes, enrich every product in `pipeline/stage2_products.json` that does not yet have a `title_en` field:
- `title_en` — translate Ukrainian name to English, remove the `(sp-0XX)` prefix and material suffix, append `| Sterling Silver 925`, max 140 chars
- `description_en` — 3–5 sentence Etsy description in English (item type, motif/meaning, material, gift closing line)
- `price_usd` — divide UAH amount by 41, round to 2 decimal places (e.g. "1390 грн" → 33.90)

Write the updated array back to `pipeline/stage2_products.json`.

## Resume support
- Image step: products already with `stage2=="done"` are skipped by the script
- Text step: products already with `title_en` are skipped

## Expected output
- `pipeline/stage2_products.json` with `local_image`, `title_en`, `description_en`, `price_usd` on every product
- `pipeline/images/{id}_wm.jpg` watermarked image files
