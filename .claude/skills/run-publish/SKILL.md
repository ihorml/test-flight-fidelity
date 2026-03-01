# /run-publish

Run Stage 3: publish pending products to Etsy as drafts (batch mode with resume).

## Prerequisites
- `pipeline/stage2_products.json` must exist (run `/run-transform` first)
- User must be logged into Etsy in the browser session
- Playwright MCP must be active

## Action

Spawn the `publisher-agent`. It will:
1. Read `pipeline/stage3_status.json` to find already-published products
2. Skip products with `stage3 == "done"` (resume support)
3. Process pending products in batches of 5
4. For each product:
   - Generate English title, description, and 13 Etsy tags using LLM
   - Navigate to `https://www.etsy.com/sell/tool/listings/create`
   - Fill the form: title, description, price (UAH→USD at 41:1), tags
   - Upload watermarked image from `local_image` path
   - Save as **Draft**
   - Update `pipeline/stage3_status.json`
5. Print live status table after each batch

## Status display (after each batch)
```
ID                                            Stage3   Etsy Title
----------------------------------------------------------------------
kulon-trikvetr-s-keltskimi-uzorami            done     Celtic Triquetra Silver Pendant 925
kulon-mishka                                  done     Bear Silver Pendant Sterling 925
kulon-luna                                    failed   -
```

## Resume
Re-running `/run-publish` will skip all `stage3 == "done"` entries and only process remaining items.
