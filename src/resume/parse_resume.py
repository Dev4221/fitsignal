"""Parse a resume (PDF or .txt) into a structured candidate profile.

Usage:
    uv run python src/resume/parse_resume.py --file data/sample/resume_analyst.txt --id sample_analyst
    uv run python src/resume/parse_resume.py --file path/to/your_resume.pdf --id devansh
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.common import MODEL, ask_json, client, db, load_prompt


def read_resume_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    return path.read_text(encoding="utf-8")


def parse(path: Path, candidate_id: str) -> dict:
    text = read_resume_text(path)
    if len(text.strip()) < 200:
        raise SystemExit(
            f"Extracted only {len(text.strip())} characters from {path.name}. "
            "If this is a scanned or image-based PDF, export a text-based "
            "version first."
        )
    prompt = load_prompt("resume_parser").replace("{{RESUME_TEXT}}", text[:15000])
    profile = ask_json(client(), prompt)

    conn = db()
    conn.execute(
        """INSERT OR REPLACE INTO candidates
           (candidate_id, display_name, source_file, profile_json, parse_model)
           VALUES (?,?,?,?,?)""",
        (candidate_id, profile.get("display_name"), path.name,
         json.dumps(profile), MODEL))
    conn.commit()
    conn.close()
    return profile


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--id", required=True, help="candidate slug, e.g. devansh")
    args = ap.parse_args()

    profile = parse(Path(args.file), args.id)
    evidenced = [s for s in profile["skills"]
                 if s.get("evidence") != "listed without supporting experience"]
    print(f"Parsed {args.id}: {len(profile['skills'])} skills "
          f"({len(evidenced)} with evidence), seniority {profile['seniority']}, "
          f"ANZSCO {profile['anzsco_best_fit']}")
    print("Review the full profile before scoring:")
    print(json.dumps(profile, indent=2)[:2000])
