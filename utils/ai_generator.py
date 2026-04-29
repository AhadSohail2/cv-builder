"""OpenAI-powered CV tailoring from profile + job analysis."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import AsyncOpenAI

from backend.models.schemas import (
    GeneratedCV,
    JobAnalysisResponse,
    KeywordMatchScore,
    TailoredExperienceItem,
    UserProfile,
)

SYSTEM_PROMPT = """You are an expert resume writer and ATS optimization assistant.
You ONLY use facts provided in the user profile and job analysis. Do not invent employers,
dates, degrees, or skills the user does not have. You may rephrase, reorder, and emphasize
existing content. Use strong action verbs. Keep wording professional and ATS-friendly
(no tables, no icons, plain text semantic content). Output valid JSON only."""


def build_user_prompt(profile: UserProfile, job: JobAnalysisResponse) -> str:
    profile_dict = profile.model_dump()
    job_dict = job.model_dump()
    return f"""## User profile (source of truth — do not add facts not present here)
{json.dumps(profile_dict, ensure_ascii=False, indent=2)}

## Job analysis (what to align with)
{json.dumps(job_dict, ensure_ascii=False, indent=2)}

## Task
Produce a JSON object with exactly these keys:
- "professional_summary": string, 3-5 sentences, tailored to the job using only profile facts
- "skills_highlighted": array of strings, subset or reordered from profile.skills, prioritized for this job
- "experience": array of objects with keys company, title, start_date, end_date, location, bullets
  - Each experience entry must correspond to one entry in profile.experience (same company/title)
  - bullets: 3-6 bullets per role, rewritten to mirror job keywords where truthful
- "education": array of objects mirroring profile.education fields (institution, degree, field, start_year, end_year, details)
- "certifications": array mirroring profile.certifications
- "contact": object with keys name, email, phone, location, linkedin, website from profile

Return ONLY raw JSON, no markdown fences."""


def _parse_json_content(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```\s*$", "", text)
    return json.loads(text)


def compute_keyword_match(cv_text: str, job_keywords: list[str]) -> KeywordMatchScore:
    """Simple overlap score between job keywords and generated CV text."""
    blob = cv_text.lower()
    matched: list[str] = []
    missing: list[str] = []
    for kw in job_keywords:
        k = kw.strip().lower()
        if len(k) < 2:
            continue
        if k in blob or k.rstrip("s") in blob:
            matched.append(kw)
        else:
            missing.append(kw)
    total = len(job_keywords) or 1
    score = round(100.0 * len(matched) / total, 1)
    return KeywordMatchScore(
        matched_keywords=matched[:50],
        missing_keywords=missing[:50],
        score_percent=min(100.0, score),
    )


def _generated_cv_from_dict(data: dict[str, Any], profile: UserProfile) -> GeneratedCV:
    exp_items: list[TailoredExperienceItem] = []
    for item in data.get("experience") or []:
        exp_items.append(
            TailoredExperienceItem(
                company=str(item.get("company", "")),
                title=str(item.get("title", "")),
                start_date=str(item.get("start_date", "")),
                end_date=str(item.get("end_date", "")),
                location=str(item.get("location", "")),
                bullets=list(item.get("bullets") or []),
            )
        )
    return GeneratedCV(
        professional_summary=str(data.get("professional_summary", "")),
        skills_highlighted=list(data.get("skills_highlighted") or []),
        experience=exp_items,
        education=list(data.get("education") or []),
        certifications=list(data.get("certifications") or []),
        contact=dict(data.get("contact") or {}),
    )


def cv_to_searchable_text(cv: GeneratedCV) -> str:
    parts = [cv.professional_summary, " ".join(cv.skills_highlighted)]
    for ex in cv.experience:
        parts.append(ex.company + " " + ex.title + " " + " ".join(ex.bullets))
    return " ".join(parts)


async def generate_tailored_cv(
    profile: UserProfile,
    job: JobAnalysisResponse,
) -> tuple[GeneratedCV, KeywordMatchScore]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    client = AsyncOpenAI(api_key=api_key)
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    completion = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(profile, job)},
        ],
        temperature=0.35,
        response_format={"type": "json_object"},
    )
    raw = completion.choices[0].message.content or "{}"
    data = _parse_json_content(raw)
    cv = _generated_cv_from_dict(data, profile)
    text = cv_to_searchable_text(cv)
    match = compute_keyword_match(text, job.keywords)
    return cv, match
