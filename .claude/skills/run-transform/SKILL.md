# /run-transform

Run Stage 2 only: download images and apply watermarks.

## Prerequisites
- `pipeline/stage1_products.json` must exist (run `/run-parse` first)
- Pillow must be installed: `pip install Pillow`

## Action

Spawn the `transformer-agent` which will:
1. Run `python scripts/transform.py`
2. Report success/failure counts

## Resume support
Products already processed (stage2=="done") are automatically skipped.

## Expected output
- `pipeline/stage2_products.json` with local_image paths added
- `pipeline/images/{id}_wm.jpg` files with "rockway.biz" watermark in bottom-right corner
