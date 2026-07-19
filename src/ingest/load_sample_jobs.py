"""Load the bundled sample postings.  uv run python src/ingest/load_sample_jobs.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.common import ROOT, db

jobs = json.loads((ROOT / "data" / "sample" / "sample_jobs.json").read_text(encoding="utf-8"))
conn = db()
n = 0
for j in jobs:
    cur = conn.execute(
        """INSERT OR IGNORE INTO jobs
           (job_id, source, title, company, location, state, salary_min,
            salary_max, work_type, classification, description, date_posted)
           VALUES (?,'sample',?,?,?,?,?,?,?,?,?,?)""",
        (j["job_id"], j["title"], j.get("company"), j.get("location"),
         j.get("state"), j.get("salary_min"), j.get("salary_max"),
         j.get("work_type"), j.get("classification"), j["description"],
         j.get("date_posted")))
    n += cur.rowcount
conn.commit()
total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
print(f"Inserted {n} new jobs ({total} total)")
conn.close()
