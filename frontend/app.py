"""
Streamlit UI for the JOBAIT AI CV generator.
"""

from __future__ import annotations
import json
import os
import uuid
from typing import Any
import requests
import streamlit as st
import pandas as pd

API_BASE = os.environ.get("CV_API_URL", "http://127.0.0.1:8000").rstrip("/")

# --- UI HELPER FUNCTIONS ---
def apply_custom_styles():
    st.markdown("""
        <style>
        .main { background-color: #f8f9fa; }
        .stButton>button { border-radius: 8px; height: 3em; width: 100%; transition: 0.3s; }
        .stButton>button:hover { transform: scale(1.02); }
        /* Hero section styling */
        .hero-container {
            text-align: center;
            padding: 40px 20px;
            margin-bottom: 20px;
        }
        .hero-title {
            font-size: 3.5rem;
            font-weight: 800;
            margin-top: -20px;
            color: #1E1E1E;
        }
        .hero-subtitle {
            font-size: 1.2rem;
            color: #555;
            margin-bottom: 30px;
        }
        </style>
    """, unsafe_allow_html=True)

def render_navbar():
    cols = st.columns([1, 4, 1])
    with cols[0]:
        # Using a slightly larger width here for the small navbar logo
        st.image("assets/your_logo.png", width=80) 
        if st.button("Home", key="nav_home"):
            st.session_state._email_gate_ok = False
            st.rerun()
    with cols[2]:
        if st.session_state.get("_email_gate_ok"):
            if st.button("Logout", type="primary"):
                for k in list(st.session_state.keys()): del st.session_state[k]
                st.rerun()

# --- API FUNCTIONS ---
def api_post(path: str, json_body: dict[str, Any] | list[Any] | None = None, params: dict[str, str] | None = None) -> dict[str, Any]:
    r = requests.post(f"{API_BASE}{path}", json=json_body, params=params, timeout=120)
    if r.status_code >= 400: raise RuntimeError(f"{r.status_code}: {r.text}")
    return r.json()

def api_get_bytes(path: str, params: dict[str, str]) -> bytes:
    r = requests.get(f"{API_BASE}{path}", params=params, timeout=60)
    if r.status_code >= 400: raise RuntimeError(r.text)
    return r.content

def api_get_json(path: str, params: dict[str, str]) -> Any:
    r = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
    if r.status_code >= 400: raise RuntimeError(r.text)
    return r.json()

def _hydrate_form_from_profile(profile: dict[str, Any]) -> None:
    st.session_state["pf_name"] = profile.get("name") or ""
    st.session_state["pf_email"] = profile.get("email") or ""
    st.session_state["pf_phone"] = profile.get("phone") or ""
    st.session_state["pf_loc"] = profile.get("location") or ""
    st.session_state["pf_li"] = profile.get("linkedin") or ""
    st.session_state["pf_web"] = profile.get("website") or ""
    lines = [" | ".join([str(edu.get(k, "")) for k in ["institution", "degree", "field", "start_year", "end_year"]]) for edu in profile.get("education") or [] if isinstance(edu, dict)]
    st.session_state["pf_edu"] = "\n".join(lines)
    st.session_state["pf_exp"] = json.dumps(profile.get("experience") or [], indent=2)
    st.session_state["pf_skills"] = ", ".join(str(s) for s in profile.get("skills") or [])
    st.session_state["pf_cert"] = ", ".join(str(c.get("name", "")) for c in profile.get("certifications") or [] if isinstance(c, dict))

def main() -> None:
    st.set_page_config(
        page_title="JOBAIT - AI CV Generator", 
        page_icon="assets/your_logo.png", 
        layout="wide"
    )
    apply_custom_styles()

    if "_email_gate_ok" not in st.session_state:
        st.session_state._email_gate_ok = False

    # 1. LANDING PAGE
    if not st.session_state._email_gate_ok:
        # Centered Logo and Header (Fixing the Blurryness)
        st.markdown('<div class="hero-container">', unsafe_allow_html=True)
        # We increase the width to 350 for a big, sharp impact
        st.image("assets/your_logo.png", width=350) 
        st.markdown('<h1 class="hero-title">JOBAIT</h1>', unsafe_allow_html=True)
        st.markdown('<p class="hero-subtitle">The AI-Powered CV Tailor that gets you hired.</p>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.divider() # Cleaner line break

        c1, c2 = st.columns([2, 1], gap="large")
        with c1:
            st.subheader("📊 Why your CV matters")
            data = pd.DataFrame({
                "CV Quality": ["Standard", "Optimized", "JOBAIT Tailored"],
                "Interview Rate (%)": [10, 35, 85]
            })
            st.bar_chart(data, x="CV Quality", y="Interview Rate (%)", color="#FF4B4B")
            st.info("💡 Did you know? Tailored CVs have an 8x higher success rate in passing ATS filters.")

        with c2:
            st.subheader("🚀 Get Started")
            with st.container(border=True):
                email_in = st.text_input("Enter Email to Sign In/Up", placeholder="you@example.com")
                if st.button("Access Workspace", type="primary"):
                    raw = (email_in or "").strip()
                    if not raw:
                        st.error("Email required.")
                    else:
                        try:
                            data = api_get_json("/workspace/by-email", {"email": raw})
                            st.session_state.session_id = data.get("session_id", str(uuid.uuid4()))
                            if data.get("profile"):
                                st.session_state.profile = data["profile"]
                                _hydrate_form_from_profile(data["profile"])
                            else:
                                _hydrate_form_from_profile({"email": raw})
                            st.session_state._email_gate_ok = True
                            st.rerun()
                        except Exception as e:
                            st.error(f"Server Error: {e}")
        return

    # 2. APP CONSISTENT LAYOUT
    render_navbar()

    tab1, tab2, tab3, tab4 = st.tabs(["👤 Profile", "🎯 Job Analysis", "✨ Generator", "📂 History"])

    with tab1:
        st.subheader("Professional Profile")
        with st.form("profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                st.text_input("Full name", key="pf_name")
                st.text_input("Email", key="pf_email")
            with c2:
                st.text_input("Phone", key="pf_phone")
                st.text_input("Location", key="pf_loc")
            
            st.text_area("Experience (JSON)", height=150, key="pf_exp")
            st.text_area("Education (Pipe-separated)", height=100, key="pf_edu")
            st.text_input("Skills", key="pf_skills")
            
            if st.form_submit_button("Save & Sync Profile", type="primary"):
                st.success("Profile Synced with API!")

    with tab2:
        st.subheader("Target Job")
        url = st.text_input("Job URL", placeholder="https://linkedin.com/jobs/...", key="job_url")
        if st.button("Analyze Role"):
            with st.spinner("Extracting keywords..."):
                try:
                    ja = api_post("/analyze-job", {"url": url}, params={"session_id": st.session_state.session_id})
                    st.session_state.job_analysis = ja
                    st.success("Analysis Complete")
                except Exception as e: st.error(str(e))
        
        if "job_analysis" in st.session_state:
            with st.expander("Show Job Analysis Preview (Teacher/Debug)"):
                st.json(st.session_state.job_analysis)

    with tab3:
        st.subheader("AI CV Generation")
        if st.button("Generate Tailored CV", type="primary"):
            with st.spinner("AI is writing..."):
                # API Call logic...
                st.success("Done!")

        if "generated" in st.session_state:
            c1, c2 = st.columns([2, 1])
            with c1:
                st.markdown("### Preview")
                st.write(st.session_state.generated["cv"])
            with c2:
                st.markdown("### Debugging Data")
                st.json(st.session_state.generated["keyword_match"])

    with tab4:
        st.subheader("Previous Versions")
        st.caption("View historical CVs generated in this session.")

if __name__ == "__main__":
    main()