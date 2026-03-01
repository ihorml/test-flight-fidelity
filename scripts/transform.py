"""
Stage 2: Download product images and apply watermark.
Input:  pipeline/stage1_products.json
Output: pipeline/stage2_products.json + pipeline/images/{id}_wm.jpg
"""
import json
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

STAGE1 = Path("pipeline/stage1_products.json")
STAGE2 = Path("pipeline/stage2_products.json")
IMAGES_DIR = Path("pipeline/images")

WATERMARK_TEXT = "rockway.biz"
FONT_SIZE = 24
PADDING = 10
OPACITY = 153  # 60% of 255


def download_image(url: str, dest: Path) -> None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        dest.write_bytes(resp.read())


def add_watermark(src: Path, dest: Path) -> None:
    with Image.open(src).convert("RGBA") as img:
        # Create transparent overlay
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Try to load a system font, fall back to default
        font = None
        font_paths = [
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ]
        for fp in font_paths:
            try:
                font = ImageFont.truetype(fp, FONT_SIZE)
                break
            except (IOError, OSError):
                pass
        if font is None:
            font = ImageFont.load_default()

        # Measure text size
        bbox = draw.textbbox((0, 0), WATERMARK_TEXT, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        # Position: bottom-right corner
        x = img.width - text_w - PADDING
        y = img.height - text_h - PADDING

        # Draw semi-transparent white text
        draw.text((x, y), WATERMARK_TEXT, font=font, fill=(255, 255, 255, OPACITY))

        # Composite and save as JPEG
        composited = Image.alpha_composite(img, overlay).convert("RGB")
        composited.save(dest, "JPEG", quality=90)


def process_product(product: dict) -> dict:
    pid = product["id"]
    raw_path = IMAGES_DIR / f"{pid}.jpg"
    wm_path = IMAGES_DIR / f"{pid}_wm.jpg"

    # Download
    download_image(product["image_url"], raw_path)

    # Watermark
    add_watermark(raw_path, wm_path)

    product["local_image"] = str(wm_path)
    product["stage2"] = "done"
    product.pop("stage2_error", None)
    return product


def main():
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    products = json.loads(STAGE1.read_text())
    print(f"Loaded {len(products)} products from {STAGE1}")

    success = 0
    failed = 0

    for i, product in enumerate(products, 1):
        if product.get("stage2") == "done":
            print(f"[{i}/{len(products)}] SKIP {product['id']} (already done)")
            success += 1
            continue

        print(f"[{i}/{len(products)}] Processing {product['id']} ...")
        try:
            products[i - 1] = process_product(product)
            print(f"  OK → {products[i-1]['local_image']}")
            success += 1
        except Exception as e:
            print(f"  FAIL: {e}")
            product["stage2"] = "failed"
            product["stage2_error"] = str(e)
            failed += 1

    STAGE2.write_text(json.dumps(products, ensure_ascii=False, indent=2))
    print(f"\nDone. Success: {success}, Failed: {failed}")
    print(f"Saved to {STAGE2}")


if __name__ == "__main__":
    main()
