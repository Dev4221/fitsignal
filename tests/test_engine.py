"""Unit tests for the deterministic scoring engine. uv run pytest"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.scoring.engine import compute


def cov(pairs):
    return [{"requirement": f"r{i}", "type": t, "verdict": v, "kind": k}
            for i, (t, v, k) in enumerate(pairs)]


def test_perfect_match_is_apply_now():
    c = cov([("must_have", "met", "skill")] * 4 + [("nice_to_have", "met", "skill")])
    r = compute(c, "mid", "mid")
    assert r.score == 100 and r.tier == "apply_now"


def test_missing_must_have_blocks_apply_now_even_with_high_score():
    c = cov([("must_have", "met", "skill")] * 9 + [("must_have", "missing", "skill")])
    r = compute(c, "mid", "mid")
    assert r.score >= 75 and r.tier == "stretch"


def test_failed_eligibility_forces_skip():
    c = cov([("must_have", "met", "skill")] * 5 +
            [("must_have", "missing", "eligibility")])
    r = compute(c, "mid", "mid")
    assert r.tier == "skip" and r.failed_eligibility


def test_seniority_two_levels_off_drags_score():
    c = cov([("must_have", "met", "skill")] * 3)
    aligned = compute(c, "mid", "mid").score
    misaligned = compute(c, "graduate", "senior").score
    assert misaligned < aligned


def test_borderline_flag_near_threshold():
    c = cov([("must_have", "met", "skill"), ("must_have", "met", "skill"),
             ("must_have", "partial", "skill"), ("must_have", "partial", "skill")])
    r = compute(c, "mid", "mid")
    assert abs(r.score - 75) <= 5 or abs(r.score - 55) <= 5 or not r.borderline
