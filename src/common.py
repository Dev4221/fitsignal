"""Shared helpers: paths, DB connection, Claude client, prompt loading."""
import json
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "fitsignal.db"
PROMPTS = ROOT / "src" / "claude_pipeline" / "prompts"

load_dotenv(ROOT / ".env")
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")


def db() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def client():
    import anthropic
    return anthropic.Anthropic()


def load_prompt(name: str) -> str:
    text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    return text.split("---", 2)[-1].strip()


def ask_json(cl, prompt: str, max_tokens: int = 2500) -> dict:
    resp = cl.messages.create(
        model=MODEL, max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = resp.content[0].text
    cleaned = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(cleaned)
