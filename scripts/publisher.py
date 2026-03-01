"""
Stage 3 helpers: status tracking for Etsy publish pipeline.
The actual publishing is performed by the publisher-agent via Playwright MCP.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

STAGE2 = Path("pipeline/stage2_products.json")
STATUS_FILE = Path("pipeline/stage3_status.json")


def load_stage2_products() -> list[dict]:
    return json.loads(STAGE2.read_text())


def load_status() -> dict[str, dict]:
    """Return status dict keyed by product id."""
    if not STATUS_FILE.exists():
        return {}
    entries = json.loads(STATUS_FILE.read_text())
    return {e["id"]: e for e in entries}


def save_status(status: dict[str, dict]) -> None:
    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATUS_FILE.write_text(
        json.dumps(list(status.values()), ensure_ascii=False, indent=2)
    )


def pending_products() -> list[dict]:
    """Return products not yet successfully published."""
    products = load_stage2_products()
    status = load_status()
    return [
        p for p in products
        if p.get("stage2") == "done" and status.get(p["id"], {}).get("stage3") != "done"
    ]


def mark_done(product_id: str, etsy_title: str, etsy_draft_url: str) -> None:
    status = load_status()
    status[product_id] = {
        "id": product_id,
        "etsy_title": etsy_title,
        "stage3": "done",
        "etsy_draft_url": etsy_draft_url,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "error": None,
    }
    save_status(status)


def mark_failed(product_id: str, error: str) -> None:
    status = load_status()
    entry = status.get(product_id, {"id": product_id})
    entry.update({
        "stage3": "failed",
        "error": error,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    })
    status[product_id] = entry
    save_status(status)


def print_status_table() -> None:
    status = load_status()
    if not status:
        print("No status entries yet.")
        return
    print(f"{'ID':<45} {'Stage3':<8} {'Etsy Title':<40}")
    print("-" * 95)
    for entry in status.values():
        print(
            f"{entry['id']:<45} "
            f"{entry.get('stage3','pending'):<8} "
            f"{entry.get('etsy_title','')[:39]:<40}"
        )


if __name__ == "__main__":
    print_status_table()
