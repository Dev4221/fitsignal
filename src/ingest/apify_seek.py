"""Ingest live SEEK job postings via an Apify scraper actor.

Requires APIFY_TOKEN in .env (free tier is sufficient for weekly pulls).
Raw responses are archived to data/raw/ before database insert, so the
pipeline can always be replayed.

Usage:
    uv run python src/ingest/apify_seek.py --keywords "data analyst" --location "All Australia" --max-items 200

Note: verify the actor id on apify.com before first run. Several SEEK
actors exist with slightly different input schemas; adjust build_input()
to match the one you rent. The rest of this module is actor-agnostic.
"""
import argparse
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "skills_mismatch.db"
RAW_DIR = ROOT / "data" / "raw"

load_dotenv(ROOT / ".env")

APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")
# Set after choosing your actor, e.g. "username~seek-scraper"
APIFY_ACTOR = os.getenv("APIFY_ACTOR", "")
RUN_SYNC_URL = "https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items"

STATE_MAP = {
    "western australia": "WA", "new south wales": "NSW", "victoria": "VIC",
    "queensland": "QLD", "south australia": "SA", "tasmania": "TAS",
    "northern territory": "NT", "australian capital territory": "ACT",
}


def build_input(keywords: str, location: str, max_items: int) -> dict:
    """Input schema for the Apify actor. ADJUST to your chosen actor's schema."""
    return {
        "keywords": keywords,
        "location": location,
        "maxItems": max_items,
    }


def normalise_state(location: str | None) -> str | None:
    if not location:
        return None
    loc = location.lower()
    for name, code in STATE_MAP.items():
        if name in loc:
            return code
    for code in STATE_MAP.values():
        if f" {code.lower()}" in f" {loc} " or loc.endswith(code.lower()):
            return code
    return None


def fetch(keywords: str, location: str, max_items: int) -> list[dict]:
    if not APIFY_TOKEN or not APIFY_ACTOR:
        raise SystemExit(
            "APIFY_TOKEN and APIFY_ACTOR must be set in .env. "
            "For local development without Apify, use load_sample.py instead."
        )
    url = RUN_SYNC_URL.format(actor=APIFY_ACTOR)
    resp = httpx.post(
        url,
        params={"token": APIFY_TOKEN},
        json=build_input(keywords, location, max_items),
        timeout=300.0,
    )
    resp.raise_for_status()
    return resp.json()


def archive_raw(items: list[dict]) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = RAW_DIR / f"seek_{stamp}.json"
    path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return path


def upsert(items: list[dict]) -> int:
    """Map actor output fields to our schema. ADJUST field names to your actor."""
    conn = sqlite3.connect(DB_PATH)
    inserted = 0
    try:
        for it in items:
            job_id = str(it.get("id") or it.get("jobId") or it.get("url", ""))
            description = it.get("description") or it.get("content") or ""
            title = it.get("title") or ""
            if not job_id or not title or not description:
                continue
            location = it.get("location") or it.get("suburb")
            cur = conn.execute(
                """INSERT OR IGNORE INTO jobs
                   (job_id, source, title, company, location, state,
                    salary_min, salary_max, work_type, classification,
                    description, date_posted)
                   VALUES (?, 'seek_apify', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    job_id, title, it.get("advertiser") or it.get("company"),
                    location, normalise_state(location),
                    it.get("salaryMin"), it.get("salaryMax"),
                    it.get("workType"), it.get("classification"),
                    description, it.get("listedAt") or it.get("datePosted"),
                ),
            )
            inserted += cur.rowcount
        conn.commit()
    finally:
        conn.close()
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keywords", default="data analyst")
    parser.add_argument("--location", default="All Australia")
    parser.add_argument("--max-items", type=int, default=200)
    args = parser.parse_args()

    items = fetch(args.keywords, args.location, args.max_items)
    raw_path = archive_raw(items)
    inserted = upsert(items)
    print(f"Fetched {len(items)} items, archived to {raw_path.name}, inserted {inserted} new jobs")


if __name__ == "__main__":
    main()
