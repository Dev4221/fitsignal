"""Score a candidate against all parsed jobs.

Usage:
    uv run python src/scoring/score_jobs.py --candidate devansh
    uv run python src/scoring/score_jobs.py --candidate devansh --job sample-0004 --repeats 5 --label eval
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.common import ask_json, client, db, load_prompt
from src.scoring.engine import compute

TIER_LABEL = {"apply_now": "APPLY", "stretch": "STRETCH", "skip": "skip"}


def score_pair(cl, template, profile, requirements):
    prompt = (template
              .replace("{{CANDIDATE_JSON}}", json.dumps(profile))
              .replace("{{REQUIREMENTS_JSON}}", json.dumps(requirements)))
    coverage_data = ask_json(cl, prompt, max_tokens=3000)
    # Attach requirement kind (eligibility etc.) from the JD parse so the
    # engine can apply the eligibility hard fail.
    kinds = {r["requirement"]: r.get("kind", "") for r in
             requirements.get("must_haves", []) + requirements.get("nice_to_haves", [])}
    for c in coverage_data.get("coverage", []):
        c["kind"] = kinds.get(c["requirement"], "")
    result = compute(coverage_data.get("coverage", []),
                     profile.get("seniority"), requirements.get("seniority"))
    return result, coverage_data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--job", default=None, help="single job_id (default: all parsed jobs)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--label", default="default")
    args = ap.parse_args()

    conn = db()
    cl = client()
    template = load_prompt("coverage_scorer")

    row = conn.execute("SELECT profile_json FROM candidates WHERE candidate_id=?",
                       (args.candidate,)).fetchone()
    if not row:
        raise SystemExit(f"No candidate '{args.candidate}'. Run parse_resume.py first.")
    profile = json.loads(row[0])

    q = """SELECT r.job_id, j.title, j.company, r.requirements_json
           FROM job_requirements r JOIN jobs j ON j.job_id = r.job_id"""
    params = ()
    if args.job:
        q += " WHERE r.job_id = ?"
        params = (args.job,)
    jobs = conn.execute(q, params).fetchall()
    if not jobs:
        raise SystemExit("No parsed jobs. Run parse_jds.py first.")

    for job_id, title, company, req_json in jobs:
        requirements = json.loads(req_json)
        for _ in range(args.repeats):
            try:
                result, coverage_data = score_pair(cl, template, profile, requirements)
            except Exception as e:
                print(f"  FAIL {job_id}: {e}")
                continue
            conn.execute(
                """INSERT INTO scores (candidate_id, job_id, score, tier,
                   borderline, coverage_json, run_label) VALUES (?,?,?,?,?,?,?)""",
                (args.candidate, job_id, result.score, result.tier,
                 int(result.borderline), json.dumps(coverage_data), args.label))
            conn.commit()
            flag = " ~borderline" if result.borderline else ""
            gaps = f" gaps: {', '.join(result.missing_must_haves)}" if result.missing_must_haves else ""
            print(f"  {result.score:3d} {TIER_LABEL[result.tier]:8s} "
                  f"{title} at {company}{flag}{gaps}")


if __name__ == "__main__":
    main()
