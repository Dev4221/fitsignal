"""Extract structured requirements from unparsed jobs.

Usage: uv run python src/claude_pipeline/parse_jds.py --limit 20
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.common import MODEL, ask_json, client, db, load_prompt

ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=50)
args = ap.parse_args()

conn = db()
cl = client()
template = load_prompt("jd_parser")
jobs = conn.execute(
    """SELECT j.job_id, j.title, j.description FROM jobs j
       LEFT JOIN job_requirements r ON r.job_id = j.job_id
       WHERE r.job_id IS NULL LIMIT ?""", (args.limit,)).fetchall()

done = failed = 0
for job_id, title, description in jobs:
    prompt = template.replace("{{TITLE}}", title).replace(
        "{{DESCRIPTION}}", description[:8000])
    try:
        data = ask_json(cl, prompt)
    except Exception as e:
        print(f"  FAIL {job_id}: {e}")
        failed += 1
        continue
    conn.execute(
        """INSERT OR REPLACE INTO job_requirements
           (job_id, requirements_json, seniority, anzsco_code, parse_model)
           VALUES (?,?,?,?,?)""",
        (job_id, json.dumps(data), data.get("seniority"),
         data.get("anzsco_code"), MODEL))
    conn.commit()
    done += 1
    print(f"  OK   {job_id}: {title} ({len(data.get('must_haves', []))} must-haves)")
print(f"\nParsed {done}, failed {failed}")
conn.close()
