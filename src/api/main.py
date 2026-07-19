import sqlite3
import json
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

MODEL = "claude-sonnet-4-6"

def load_prompt(name):
    from pathlib import Path
    text = (Path("src/claude_pipeline/prompts") / f"{name}.md").read_text(encoding="utf-8")
    return text.split("---", 2)[-1].strip()

@app.get("/")
def hello():
    return {"message": "FitSignal is running"}

@app.get("/scores/{candidate_id}")
def get_scores(candidate_id: str):
    conn = sqlite3.connect("data/fitsignal.db")
    rows = conn.execute("""
        SELECT j.title, j.company, j.location, s.score, s.tier, s.job_id
        FROM scores s
        JOIN jobs j ON j.job_id = s.job_id
        WHERE s.candidate_id = ?
        ORDER BY s.score DESC
    """, (candidate_id,)).fetchall()
    conn.close()
    return [{"title": r[0], "company": r[1], "location": r[2],
             "score": r[3], "tier": r[4], "job_id": r[5]} for r in rows]

@app.get("/scores/{candidate_id}/{job_id}")
def get_score_detail(candidate_id: str, job_id: str):
    conn = sqlite3.connect("data/fitsignal.db")
    row = conn.execute("""
        SELECT s.coverage_json, s.score, s.tier
        FROM scores s
        WHERE s.candidate_id = ? AND s.job_id = ?
    """, (candidate_id, job_id)).fetchone()
    conn.close()
    return {"score": row[1], "tier": row[2], "coverage": json.loads(row[0])}

@app.get("/candidate/{candidate_id}")
def get_candidate(candidate_id: str):
    conn = sqlite3.connect("data/fitsignal.db")
    row = conn.execute(
        "SELECT profile_json FROM candidates WHERE candidate_id = ?",
        (candidate_id,)).fetchone()
    conn.close()
    profile = json.loads(row[0])
    return {
        "display_name": profile["display_name"],
        "seniority": profile["seniority"],
        "years_total": profile["years_total"],
        "skills_total": len(profile["skills"]),
        "skills_evidenced": len([s for s in profile["skills"] if "listed without" not in s.get("evidence", "")]),
        "achievements": profile["achievements"]
    }

@app.post("/generate/{candidate_id}/{job_id}/{doc_type}")
def generate_doc(candidate_id: str, job_id: str, doc_type: str):
    import anthropic as ant
    conn = sqlite3.connect("data/fitsignal.db")
    profile = json.loads(conn.execute(
        "SELECT profile_json FROM candidates WHERE candidate_id=?",
        (candidate_id,)).fetchone()[0])
    row = conn.execute(
        """SELECT s.coverage_json, j.title, j.company
           FROM scores s JOIN jobs j ON j.job_id = s.job_id
           WHERE s.candidate_id=? AND s.job_id=?""",
        (candidate_id, job_id)).fetchone()
    conn.close()

    coverage = json.loads(row[0])
    title, company = row[1], row[2]
    prompt = (load_prompt(doc_type)
        .replace("{{CANDIDATE_JSON}}", json.dumps(profile))
        .replace("{{COVERAGE_JSON}}", json.dumps(coverage))
        .replace("{{TITLE}}", title)
        .replace("{{COMPANY}}", company))

    cl = ant.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    resp = cl.messages.create(
        model=MODEL,
        max_tokens=2000,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[{"role": "user", "content": prompt}]
    )
    text = " ".join(b.text for b in resp.content if hasattr(b, "text"))
    return {"result": text}