"""Job posting URL scraping with BeautifulSoup."""

from __future__ import annotations

import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from backend.models.schemas import JobAnalysisResponse

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

TIMEOUT_S = 25
MAX_TEXT_LEN = 50_000

# Common soft-skill / filler words to de-prioritize for keyword extraction
_STOP = frozenset(
    "the a an and or for to of in on at with by from as is are was were be been "
    "we our you your they their this that will can may must should could would "
    "all any some more most other into about over such than then also not no "
    "opportunity team work experience years year working strong excellent good "
    "ability skills required preferred plus including responsibilit".split()
)


def validate_job_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("URL must use http or https")
    if not parsed.netloc:
        raise ValueError("Invalid URL: missing host")


def fetch_html(url: str) -> str:
    validate_job_url(url)
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=TIMEOUT_S)
    resp.raise_for_status()
    ctype = resp.headers.get("Content-Type", "")
    if "html" not in ctype.lower() and "text" not in ctype.lower():
        # Some servers omit charset; still try parse if body looks like HTML
        if not resp.text.lstrip().lower().startswith("<!") and "<html" not in resp.text[:2000].lower():
            raise ValueError(f"Unexpected content type: {ctype or 'unknown'}")
    return resp.text[:MAX_TEXT_LEN]


def _visible_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _guess_title(soup: BeautifulSoup, text: str) -> str:
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og["content"].strip()[:200]
    if soup.title and soup.title.string:
        return soup.title.string.strip()[:200]
    first = text.split("\n", 1)[0].strip()
    if len(first) < 120:
        return first
    return "Job posting"


def _split_bullets(block: str) -> list[str]:
    out: list[str] = []
    for line in block.split("\n"):
        line = re.sub(r"^[\-\*\u2022\d\.\)\s]+", "", line.strip())
        if len(line) > 15:
            out.append(line[:500])
    return out[:25]


def _extract_sections(text: str) -> tuple[list[str], list[str]]:
    """Heuristic split into responsibilities vs requirements block."""
    lower = text.lower()
    responsibilities: list[str] = []
    requirements_skills: list[str] = []

    markers_resp = ("responsibilit", "what you'll do", "what you will do", "role", "duties")
    markers_req = ("requirement", "qualification", "skills", "you have", "must have", "nice to have")

    idx_resp = min((lower.find(m) for m in markers_resp if lower.find(m) >= 0), default=-1)
    idx_req = min((lower.find(m) for m in markers_req if lower.find(m) >= 0), default=-1)

    chunks: list[str] = []
    if idx_resp >= 0:
        end = idx_req if idx_req > idx_resp else len(text)
        chunk = text[idx_resp : min(end, idx_resp + 8000)]
        chunks.append(chunk)

    if idx_req >= 0:
        chunk = text[idx_req : idx_req + 8000]
        chunks.append(chunk)

    if not chunks:
        chunks = [text[:12000]]

    for chunk in chunks:
        bullets = _split_bullets(chunk)
        if not responsibilities and any("responsibilit" in chunk.lower() or "role" in chunk.lower() for _ in [0]):
            responsibilities.extend(bullets[:15])
        if "skill" in chunk.lower() or "requirement" in chunk.lower() or "qualification" in chunk.lower():
            requirements_skills.extend(bullets[:15])

    if not responsibilities:
        responsibilities = _split_bullets(text[:6000])[:12]

    return responsibilities[:20], requirements_skills[:20]


def _keywords_from_text(text: str, limit: int = 40) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z+\-#\.]{1,}", text)
    seen: set[str] = set()
    out: list[str] = []
    for w in words:
        lw = w.lower()
        if lw in _STOP or len(lw) < 3:
            continue
        key = lw.rstrip("s") if len(lw) > 4 else lw
        if key not in seen:
            seen.add(key)
            out.append(w if w.isupper() and len(w) <= 6 else w[:1].upper() + w[1:])
        if len(out) >= limit:
            break
    return out


def analyze_job_posting(url: str) -> JobAnalysisResponse:
    """
    Fetch and parse a job posting page. Returns structured fields; best-effort for diverse sites.
    """
    html = fetch_html(url)
    soup = BeautifulSoup(html, "html.parser")
    text = _visible_text(soup)
    if len(text) < 80:
        raise ValueError("Could not extract enough text from the page (blocked or non-HTML)")

    title = _guess_title(soup, text)
    responsibilities, req_bullets = _extract_sections(text)

    skill_like: list[str] = []
    for b in req_bullets:
        if re.search(
            r"\b(python|java|sql|aws|gcp|azure|kubernetes|docker|react|node|api|ml|ai|agile|scrum)\b",
            b,
            re.I,
        ):
            skill_like.append(b)
    required_skills = skill_like if skill_like else req_bullets[:12]

    keywords = _keywords_from_text(text, limit=45)
    excerpt = text[:1500].replace("\n", " ")

    return JobAnalysisResponse(
        job_title=title,
        required_skills=list(dict.fromkeys(required_skills))[:20],
        responsibilities=list(dict.fromkeys(responsibilities))[:20],
        keywords=keywords,
        raw_excerpt=excerpt,
        source_url=url,
    )
