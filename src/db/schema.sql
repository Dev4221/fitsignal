-- FitSignal: job fit scorer grounded in Australian labour market data
-- SQLite schema (MVP), ports to PostgreSQL with AUTOINCREMENT -> SERIAL.

CREATE TABLE IF NOT EXISTS jobs (
    job_id          TEXT PRIMARY KEY,
    source          TEXT NOT NULL,             -- 'seek_apify' | 'sample'
    title           TEXT NOT NULL,
    company         TEXT,
    location        TEXT,
    state           TEXT,
    salary_min      INTEGER,
    salary_max      INTEGER,
    work_type       TEXT,
    classification  TEXT,
    description     TEXT NOT NULL,
    date_posted     TEXT,
    ingested_at     TEXT DEFAULT (datetime('now'))
);

-- Structured requirements extracted from each JD by Claude
CREATE TABLE IF NOT EXISTS job_requirements (
    job_id          TEXT PRIMARY KEY REFERENCES jobs(job_id),
    requirements_json TEXT NOT NULL,           -- full JD-parser output
    seniority       TEXT,
    anzsco_code     TEXT,
    parse_model     TEXT,
    parsed_at       TEXT DEFAULT (datetime('now'))
);

-- Candidate profiles parsed from resumes (demo mode: you + synthetic samples)
CREATE TABLE IF NOT EXISTS candidates (
    candidate_id    TEXT PRIMARY KEY,          -- slug, e.g. 'devansh'
    display_name    TEXT,
    source_file     TEXT,
    profile_json    TEXT NOT NULL,             -- full resume-parser output
    parse_model     TEXT,
    parsed_at       TEXT DEFAULT (datetime('now'))
);

-- One row per scoring run (repeat runs kept for the eval harness)
CREATE TABLE IF NOT EXISTS scores (
    score_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_id    TEXT NOT NULL REFERENCES candidates(candidate_id),
    job_id          TEXT NOT NULL REFERENCES jobs(job_id),
    score           INTEGER NOT NULL,          -- 0-100, deterministic math
    tier            TEXT NOT NULL,             -- apply_now | stretch | skip
    borderline      INTEGER DEFAULT 0,         -- within buffer of a threshold
    coverage_json   TEXT NOT NULL,             -- verdicts + evidence + tips
    run_label       TEXT DEFAULT 'default',    -- 'default' | 'eval'
    scored_at       TEXT DEFAULT (datetime('now'))
);

-- JSA IVI: market demand context joined into results (ported from Option 1)
CREATE TABLE IF NOT EXISTS ivi_vacancies (
    anzsco_code     TEXT NOT NULL,
    state           TEXT NOT NULL,
    month           TEXT NOT NULL,
    vacancy_count   REAL,
    PRIMARY KEY (anzsco_code, state, month)
);

CREATE INDEX IF NOT EXISTS idx_scores_pair ON scores(candidate_id, job_id);
CREATE INDEX IF NOT EXISTS idx_scores_tier ON scores(tier);
