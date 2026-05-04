"""
Streamlit UI for the AI CV generator.
Run from project root: streamlit run frontend/app.py
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any

import requests
import streamlit as st

API_BASE = os.environ.get("CV_API_URL", "http://127.0.0.1:8000").rstrip("/")


def api_post(
    path: str,
    json_body: dict[str, Any] | list[Any] | None = None,
    params: dict[str, str] | None = None,
) -> dict[str, Any]:
    r = requests.post(f"{API_BASE}{path}", json=json_body, params=params, timeout=120)
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(f"{r.status_code}: {detail}")
    return r.json()


def api_get_bytes(path: str, params: dict[str, str]) -> bytes:
    r = requests.get(f"{API_BASE}{path}", params=params, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code}: {r.text}")
    return r.content


def api_get_json(path: str, params: dict[str, str]) -> Any:
    r = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code}: {r.text}")
    return r.json()


def _hydrate_form_from_profile(profile: dict[str, Any]) -> None:
    st.session_state["pf_name"] = profile.get("name") or ""
    st.session_state["pf_email"] = profile.get("email") or ""
    st.session_state["pf_phone"] = profile.get("phone") or ""
    st.session_state["pf_loc"] = profile.get("location") or ""
    st.session_state["pf_li"] = profile.get("linkedin") or ""
    st.session_state["pf_web"] = profile.get("website") or ""

    lines: list[str] = []
    for edu in profile.get("education") or []:
        if not isinstance(edu, dict):
            continue
        lines.append(
            " | ".join(
                [
                    str(edu.get("institution", "")),
                    str(edu.get("degree", "")),
                    str(edu.get("field", "")),
                    str(edu.get("start_year") or ""),
                    str(edu.get("end_year") or ""),
                ]
            )
        )
    st.session_state["pf_edu"] = "\n".join(lines)

    exp = profile.get("experience") or []
    st.session_state["pf_exp"] = (
        json.dumps(exp, indent=2, ensure_ascii=False) if exp else ""
    )

    skills = profile.get("skills") or []
    st.session_state["pf_skills"] = ", ".join(str(s) for s in skills)

    certs = profile.get("certifications") or []
    names: list[str] = []
    for c in certs:
        if isinstance(c, dict) and c.get("name"):
            names.append(str(c["name"]))
    st.session_state["pf_cert"] = ", ".join(names)


def main() -> None:
    st.set_page_config(page_title="AI CV Generator", page_icon="📄", layout="wide")

    if "_email_gate_ok" not in st.session_state:
        st.session_state._email_gate_ok = False

    if not st.session_state._email_gate_ok:
        st.title("AI-powered CV generator")
        st.caption("Enter the email on your saved profile to load your workspace from the server.")
        email_in = st.text_input("Email", key="gate_email", placeholder="you@example.com")
        err_key = "_gate_error"
        if err := st.session_state.pop(err_key, None):
            st.error(err)
        if st.button("Continue", type="primary"):
            raw = (email_in or "").strip()
            if not raw:
                st.session_state[err_key] = "Enter your email."
                st.rerun()
            try:
                data = api_get_json("/workspace/by-email", {"email": raw})
            except Exception as e:
                st.session_state[err_key] = str(e)
                st.rerun()
                return

            if data.get("found") and data.get("session_id"):
                sid = data["session_id"]
                st.session_state.session_id = sid
                if data.get("profile"):
                    st.session_state.profile = data["profile"]
                    _hydrate_form_from_profile(data["profile"])
                else:
                    _hydrate_form_from_profile({"email": raw})
                if ja := data.get("job_analysis"):
                    st.session_state.job_analysis = ja
                    st.session_state.job_url = ja.get("source_url") or ""
                else:
                    st.session_state.pop("job_analysis", None)
                    st.session_state.job_url = ""
                if data.get("cv") and data.get("keyword_match"):
                    st.session_state.generated = {
                        "session_id": sid,
                        "cv": data["cv"],
                        "keyword_match": data["keyword_match"],
                    }
                    st.session_state["edit_full_json"] = json.dumps(
                        data["cv"], indent=2, ensure_ascii=False
                    )
                else:
                    st.session_state.pop("generated", None)
                    st.session_state.pop("edit_full_json", None)
            else:
                st.session_state.session_id = str(uuid.uuid4())
                _hydrate_form_from_profile({"email": raw})
                st.session_state.pop("profile", None)
                st.session_state.pop("job_analysis", None)
                st.session_state.job_url = ""
                st.session_state.pop("generated", None)
                st.session_state.pop("edit_full_json", None)

            st.session_state._email_gate_ok = True
            st.rerun()
        return

    st.title("AI-powered CV generator")
    st.caption("Tailor your resume to a job posting using FastAPI + OpenAI.")

    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    sid = st.session_state.session_id

    with st.sidebar:
        st.subheader("Session")
        st.code(sid[:8] + "…", language="text")
        if st.button("Change email"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()
        st.markdown(f"API: `{API_BASE}`")
        st.caption("PDF: tab 3 → Export PDF — Compact, Chronological, or Functional (`?format=` on `/export-pdf`).")

    tab1, tab2, tab3, tab4 = st.tabs(
        ["1. Profile", "2. Job URL", "3. Generate & preview", "4. Versions"]
    )

    with tab1:
        st.subheader("Your profile")
        with st.form("profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Full name", key="pf_name")
                email = st.text_input("Email", key="pf_email")
                phone = st.text_input("Phone", key="pf_phone")
                location = st.text_input("Location", key="pf_loc")
            with c2:
                linkedin = st.text_input("LinkedIn (optional)", key="pf_li")
                website = st.text_input("Website (optional)", key="pf_web")

            st.markdown("**Education** — one block per line: `Institution | Degree | Field | Start | End`")
            edu_text = st.text_area(
                "Education lines",
                height=100,
                placeholder="State University | BSc | Computer Science | 2018 | 2022",
                key="pf_edu",
            )
            st.markdown("**Experience** — JSON array or use simple lines after saving once.")
            exp_text = st.text_area(
                "Experience (JSON)",
                height=180,
                placeholder='[{"company":"Acme","title":"Engineer","start_date":"2022-01","end_date":"Present","location":"Remote","bullets":["Shipped feature X","Cut latency 20%"]}]',
                key="pf_exp",
            )
            skills_raw = st.text_input("Skills (comma-separated)", key="pf_skills")
            cert_text = st.text_input("Certifications (optional, comma-separated names)", key="pf_cert")

            submitted = st.form_submit_button("Save profile to API")

        if submitted:
            if not name.strip() or not email.strip():
                st.error("Name and email are required.")
            else:
                education = []
                for line in (edu_text or "").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    parts = [p.strip() for p in line.split("|")]
                    while len(parts) < 5:
                        parts.append("")
                    education.append(
                        {
                            "institution": parts[0],
                            "degree": parts[1],
                            "field": parts[2],
                            "start_year": parts[3] or None,
                            "end_year": parts[4] or None,
                            "details": "",
                        }
                    )
                skills = [s.strip() for s in (skills_raw or "").split(",") if s.strip()]
                certifications = [{"name": n.strip(), "issuer": "", "year": None} for n in (cert_text or "").split(",") if n.strip()]
                try:
                    experience = json.loads(exp_text) if exp_text.strip() else []
                except json.JSONDecodeError as e:
                    st.error(f"Invalid experience JSON: {e}")
                    experience = []

                profile = {
                    "name": name.strip(),
                    "email": email.strip(),
                    "phone": phone.strip(),
                    "location": location.strip(),
                    "education": education,
                    "experience": experience,
                    "skills": skills,
                    "certifications": certifications,
                    "linkedin": linkedin.strip(),
                    "website": website.strip(),
                }
                try:
                    api_post("/profile", {"session_id": sid, "profile": profile})
                    st.session_state.profile = profile
                    st.success("Profile saved.")
                except Exception as e:
                    st.error(str(e))

        if "profile" in st.session_state:
            with st.expander("Saved profile (read-only)"):
                st.json(st.session_state.profile)

    with tab2:
        st.subheader("Job posting")
        url = st.text_input("Job posting URL", placeholder="https://example.com/jobs/123", key="job_url")
        if st.button("Analyze job"):
            if not url.strip():
                st.warning("Enter a URL.")
            else:
                try:
                    ja = api_post("/analyze-job", {"url": url.strip()}, params={"session_id": sid})
                    st.session_state.job_analysis = ja
                    st.success("Job analyzed.")
                except Exception as e:
                    st.error(str(e))

        if "job_analysis" in st.session_state:
            ja = st.session_state.job_analysis
            st.markdown(f"### {ja.get('job_title', 'Role')}")
            st.markdown("**Keywords (sample)**")
            st.write(", ".join(ja.get("keywords", [])[:25]))
            with st.expander("Full job analysis JSON"):
                st.json(ja)

    with tab3:
        st.subheader("Generate tailored CV")
        col_a, col_b = st.columns(2)
        with col_a:
            gen_btn = st.button("Generate CV", type="primary", use_container_width=True)
        with col_b:
            st.caption("Requires saved profile and successful job analysis.")

        if gen_btn:
            if "profile" not in st.session_state:
                st.error("Save your profile in tab 1 first.")
            elif "job_analysis" not in st.session_state:
                st.error("Analyze a job URL in tab 2 first.")
            else:
                with st.spinner("Calling OpenAI…"):
                    try:
                        body = {
                            "session_id": sid,
                            "profile": st.session_state.profile,
                            "job_analysis": st.session_state.job_analysis,
                        }
                        out = api_post("/generate-cv", body)
                        st.session_state.generated = out
                        st.session_state["edit_full_json"] = json.dumps(out["cv"], indent=2, ensure_ascii=False)
                        st.session_state.pop("pdf_export_cache", None)
                        st.success("CV generated.")
                    except Exception as e:
                        st.error(str(e))

        if "generated" in st.session_state:
            out = st.session_state.generated
            km = out.get("keyword_match", {})
            st.metric("Keyword match score", f"{km.get('score_percent', 0)}%")
            with st.expander("Matched / missing keywords"):
                st.write("Matched:", ", ".join(km.get("matched_keywords", [])[:20]))
                st.write("Missing:", ", ".join(km.get("missing_keywords", [])[:20]))

            cv = out["cv"]
            st.markdown("### Preview")
            summ = cv.get("professional_summary", "")
            st.markdown("#### Summary")
            st.markdown(summ)
            st.markdown("#### Skills")
            st.write(", ".join(cv.get("skills_highlighted", [])))
            st.markdown("#### Experience")
            for ex in cv.get("experience", []):
                st.markdown(f"**{ex.get('title')}** — {ex.get('company')}")
                for b in ex.get("bullets", []):
                    st.markdown(f"- {b}")

            st.markdown("---")
            st.subheader("Edit before download")
            new_summary = st.text_area("Professional summary", value=summ, height=150, key="edit_sum")
            skills_line = st.text_input(
                "Skills (comma-separated)",
                value=", ".join(cv.get("skills_highlighted", [])),
                key="edit_skills",
            )
            if "edit_full_json" not in st.session_state:
                st.session_state["edit_full_json"] = json.dumps(cv, indent=2, ensure_ascii=False)
            edited_json = st.text_area(
                "Full CV JSON (advanced)",
                height=320,
                key="edit_full_json",
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Apply text edits to CV"):
                    try:
                        data = json.loads(edited_json)
                        data["professional_summary"] = new_summary
                        data["skills_highlighted"] = [s.strip() for s in skills_line.split(",") if s.strip()]
                        updated = api_post("/save-cv-edit", data, params={"session_id": sid})
                        st.session_state.generated = updated
                        st.session_state["edit_full_json"] = json.dumps(data, indent=2, ensure_ascii=False)
                        st.session_state.pop("pdf_export_cache", None)
                        st.success("Edits saved to API.")
                    except Exception as e:
                        st.error(str(e))
            with c2:
                try:
                    md_bytes = api_get_bytes("/export-markdown", {"session_id": sid})
                    st.download_button(
                        "Download Markdown",
                        data=md_bytes,
                        file_name="cv.md",
                        mime="text/markdown",
                        use_container_width=True,
                    )
                except Exception as e:
                    st.caption(str(e))

            st.markdown("---")
            st.subheader("Export PDF")
            st.caption(
                "Chronological and functional layouts use styled HTML (WeasyPrint). "
                "Install backend dependencies (`jinja2`, `weasyprint`) and OS fonts/Cairo for those options."
            )
            pdf_layout = st.radio(
                "Layout",
                ("reportlab", "chronological", "functional"),
                horizontal=True,
                format_func=lambda x: {
                    "reportlab": "Compact",
                    "chronological": "Chronological",
                    "functional": "Functional (skills-first)",
                }[x],
                key="pdf_layout_choice",
                help=(
                    "Compact: plain ReportLab PDF. Chronological: timeline, experience bullets, optional projects. "
                    "Functional: skills block + short job list + education and certifications."
                ),
            )
            layout_detail = {
                "reportlab": "Single-column ATS-style PDF (fast, no extra system libraries).",
                "chronological": "Helvetica-style résumé with full experience and education sections.",
                "functional": "Skills and achievements up front; brief work history below.",
            }[pdf_layout]
            st.caption(layout_detail)

            cache = st.session_state.get("pdf_export_cache")
            cache_ok = (
                isinstance(cache, dict)
                and cache.get("format") == pdf_layout
                and cache.get("bytes")
            )
            if cache_ok:
                st.success("PDF ready — download below, or change layout and build again.")
                st.download_button(
                    "Download PDF",
                    data=cache["bytes"],
                    file_name=cache.get("file_name") or f"cv-{pdf_layout}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="download_pdf_ready",
                )

            prep_cols = st.columns([1, 2])
            with prep_cols[0]:
                build_clicked = st.button(
                    "Build PDF",
                    type="primary",
                    use_container_width=True,
                    help="Calls the API once and stores the file for download (avoids refetching on every page interaction).",
                )
            with prep_cols[1]:
                if build_clicked:
                    try:
                        pdf_bytes = api_get_bytes(
                            "/export-pdf",
                            {"session_id": sid, "format": pdf_layout},
                        )
                        names = {
                            "reportlab": f"cv-{sid[:8]}.pdf",
                            "chronological": f"cv-chronological-{sid[:8]}.pdf",
                            "functional": f"cv-functional-{sid[:8]}.pdf",
                        }
                        st.session_state.pdf_export_cache = {
                            "format": pdf_layout,
                            "bytes": pdf_bytes,
                            "file_name": names[pdf_layout],
                        }
                        st.rerun()
                    except Exception as e:
                        st.session_state.pop("pdf_export_cache", None)
                        st.error(str(e))
                elif not cache_ok:
                    st.info("Choose a layout and click **Build PDF**, then download.")

    with tab4:
        st.subheader("Saved CV versions (this session)")
        try:
            versions = api_get_json("/cv-versions", {"session_id": sid})
            if not versions:
                st.info("No versions yet — generate a CV in tab 3.")
            for v in reversed(versions):
                with st.expander(f"{v.get('created_at', '')} — {v.get('job_title', '')}"):
                    st.json(v.get("cv"))
        except Exception as e:
            st.warning(str(e))


if __name__ == "__main__":
    main()
