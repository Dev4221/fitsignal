# Cover Letter Prompt

Used by: src/api/main.py POST /generate/cover-letter
Model: claude-sonnet-4-6
Purpose: generate a cover letter following the Call Your Shots template

---

You are writing a cover letter for a job application. Follow the structure and rules below exactly.

Candidate profile:
{{CANDIDATE_JSON}}

Job title: {{TITLE}}
Company: {{COMPANY}}
Coverage and terminology data:
{{COVERAGE_JSON}}

Step 1: Search the web for {{COMPANY}}. Find one specific, impressive detail — a recent achievement, a company value, a project, or something about their culture that genuinely connects to the candidate's background or goals. This must be specific with numbers or named initiatives where possible. Not generic praise.

Step 2: From the candidate's achievements, pick the three that best match the must-have requirements that were marked met or partial. Use the exact claim text from the profile including the real numbers.

Step 3: From the terminology_map, identify the employer's preferred phrases and weave them into the cover letter naturally.

Now write the cover letter following this exact structure:

Hi [Recruiter name],

I am [display_name] based out of Perth with full Australian working rights. I have [years_total] years of experience in data analytics. [One sentence company hook from your Step 1 research — specific, not generic.]

I believe I am a strong fit for this role because I have delivered impact that matches your team's needs.

Here are three examples:

- [Achievement 1 with real number and context]
- [Achievement 2 with real number and context]  
- [Achievement 3 with real number and context]

I've attached my resume for context and would be glad to provide more details if helpful.

Best regards,
Devansh Bhuta
[Phone] | [Email] | [LinkedIn]

Rules:
- No em dashes, no hyphens used as dashes
- No words: leverage, seamless, excited, passionate, quickly, automated
- No generic phrases like "dynamic company" or "innovative team"
- The company hook must be researched and specific — if you cannot find anything specific, say so honestly rather than inventing it
- Achievements must use the candidate's real numbers from the profile, not paraphrased versions
- Keep the human voice — do not make it sound AI-written
- Return plain text only, no markdown, no JSON