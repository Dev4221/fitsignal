"""Deterministic score computation from a Claude coverage matrix.

Design principle: Claude judges evidence (met / partial / missing per
requirement); this module turns those verdicts into a number. The LLM
never outputs a score, so scoring weights are transparent, versioned,
and defensible in an interview.

Weights and thresholds are module constants: change them here, rerun
evals, commit both together.
"""
from dataclasses import dataclass

VERDICT_VALUE = {"met": 1.0, "partial": 0.5, "missing": 0.0}

W_MUST = 0.65        # must-have coverage
W_NICE = 0.20        # nice-to-have coverage
W_SENIORITY = 0.15   # seniority alignment

SENIORITY_ORDER = ["graduate", "junior", "mid", "senior", "lead"]

TIER_APPLY = 75      # score floor for apply_now
TIER_STRETCH = 55    # score floor for stretch
BUFFER = 5           # borderline flag within this distance of a threshold


@dataclass
class ScoreResult:
    score: int
    tier: str
    borderline: bool
    must_coverage: float
    nice_coverage: float
    seniority_alignment: float
    missing_must_haves: list
    failed_eligibility: bool


def seniority_alignment(candidate: str | None, job: str | None) -> float:
    if not candidate or not job:
        return 0.6
    try:
        gap = abs(SENIORITY_ORDER.index(candidate) - SENIORITY_ORDER.index(job))
    except ValueError:
        return 0.6
    return {0: 1.0, 1: 0.6}.get(gap, 0.2)


def compute(coverage: list[dict], candidate_seniority: str | None,
            job_seniority: str | None) -> ScoreResult:
    musts = [c for c in coverage if c["type"] == "must_have"]
    nices = [c for c in coverage if c["type"] == "nice_to_have"]

    must_cov = (sum(VERDICT_VALUE[c["verdict"]] for c in musts) / len(musts)
                if musts else 1.0)
    nice_cov = (sum(VERDICT_VALUE[c["verdict"]] for c in nices) / len(nices)
                if nices else 1.0)
    sen = seniority_alignment(candidate_seniority, job_seniority)

    score = round(100 * (W_MUST * must_cov + W_NICE * nice_cov + W_SENIORITY * sen))

    missing = [c["requirement"] for c in musts if c["verdict"] == "missing"]
    # Eligibility (working rights, clearances, location) is pass/fail:
    # a missing eligibility requirement caps the tier at skip regardless
    # of score, because applying is wasted effort.
    failed_elig = any(
        c["verdict"] == "missing" and "eligib" in str(c.get("kind", "")).lower()
        for c in musts
    )

    if failed_elig:
        tier = "skip"
    elif score >= TIER_APPLY and not missing:
        tier = "apply_now"
    elif score >= TIER_STRETCH and len(missing) <= 1:
        tier = "stretch"
    else:
        tier = "skip"

    borderline = (
        abs(score - TIER_APPLY) <= BUFFER
        or abs(score - TIER_STRETCH) <= BUFFER
        or (score >= TIER_APPLY and len(missing) == 1)
    )

    return ScoreResult(
        score=score, tier=tier, borderline=borderline,
        must_coverage=round(must_cov, 3), nice_coverage=round(nice_cov, 3),
        seniority_alignment=sen, missing_must_haves=missing,
        failed_eligibility=failed_elig,
    )
