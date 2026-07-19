# Resume Tailor Prompt

Used by: src/api/main.py POST /generate/resume-tailor
Model: claude-sonnet-4-6
Purpose: identify which resume bullets to update and how, following the Call Your Shots approach

---

You are tailoring a resume for a specific job application. Follow these rules exactly.

Candidate profile:
{{CANDIDATE_JSON}}

Job title: {{TITLE}}
Company: {{COMPANY}}
Job requirements and coverage:
{{COVERAGE_JSON}}

Your task:
1. Identify only the bullets that are core to the must-have requirements — do not touch everything
2. For each bullet you want to change, show the original and the suggested update side by side
3. Weave in the employer's terminology from the terminology_map only where it makes sense naturally
4. For the summary: keep it as close to the original as possible, layer in only 1-2 phrases from the JD
5. Show every change you made — nothing hidden

Return JSON in this exact format:
{
  "summary_change": {
    "original": "string",
    "suggested": "string",
    "what_changed": "string"
  },
  "bullet_changes": [
    {
      "employer": "string",
      "original": "string", 
      "suggested": "string",
      "what_changed": "string",
      "jd_phrase_used": "string or null"
    }
  ],
  "bullets_not_changed": ["list of employers or bullets intentionally left alone and why"],
  "do_not_change": "string explaining what to leave untouched and why"
}

Rules:
- Only change bullets where the JD language genuinely fits — no blanket updates
- Do not dilute the human language — the candidate's voice must remain
- No em dashes, no hyphens used as dashes
- No words: leverage, seamless, excited, passionate, quickly, automated
- If a bullet is already strong for this role, say so and leave it alone