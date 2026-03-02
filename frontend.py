import requests
import streamlit as st

API_URL = "http://localhost:8000/audit"

st.set_page_config(page_title="Brand Guardian AI", page_icon="🛡️", layout="wide")

st.title("🛡️ Brand Guardian AI")
st.caption("Paste any YouTube ad URL to run a full compliance audit.")

video_url = st.text_input("YouTube URL", placeholder="https://youtu.be/...")

if st.button("Run Audit", type="primary", disabled=not video_url):
    with st.spinner("Downloading & analysing video — this takes ~2 minutes..."):
        try:
            response = requests.post(API_URL, json={"video_url": video_url}, timeout=600)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.ConnectionError:
            st.error("Cannot reach the API. Make sure the FastAPI server is running:\n\n`uv run uvicorn backend.src.api.server:app --reload`")
            st.stop()
        except Exception as e:
            st.error(f"Request failed: {e}")
            st.stop()

    status       = data.get("status", "UNKNOWN")
    violations   = data.get("compliance_results", [])
    transcript   = data.get("transcript") or ""
    ocr_text     = data.get("ocr_text") or []
    metadata     = data.get("video_metadata") or {}
    final_report = data.get("final_report", "No report generated.")

    # ── Top status bar ─────────────────────────────────────────────────────────
    if status == "PASS":
        st.success("## ✅ PASS — No compliance violations found.")
    else:
        st.error(f"## ❌ FAIL — {len(violations)} violation(s) detected.")

    st.divider()

    # ── Two-column layout ──────────────────────────────────────────────────────
    left, right = st.columns([1.2, 1])

    # ── LEFT: Violations ───────────────────────────────────────────────────────
    with left:
        st.subheader(f"🚨 Violations ({len(violations)})")

        if violations:
            critical = [v for v in violations if v.get("severity") == "CRITICAL"]
            others   = [v for v in violations if v.get("severity") != "CRITICAL"]

            for v in critical + others:
                severity = v.get("severity", "INFO")
                if severity == "CRITICAL":
                    icon, color = "🔴", "red"
                elif severity in ("MAJOR", "WARNING"):
                    icon, color = "🟡", "orange"
                else:
                    icon, color = "🔵", "blue"

                with st.container(border=True):
                    st.markdown(f"**{icon} [{severity}] {v.get('category', '')}**")
                    st.write(v.get("description", ""))
        else:
            st.info("No violations found.")

        st.divider()

        # ── Summary ────────────────────────────────────────────────────────────
        st.subheader("📋 AI Summary")
        st.write(final_report)

    # ── RIGHT: Evidence ────────────────────────────────────────────────────────
    with right:
        # Video metadata
        if metadata:
            st.subheader("📹 Video Info")
            cols = st.columns(2)
            cols[0].metric("Duration", f"{metadata.get('duration', '?')}s")
            cols[1].metric("Platform", metadata.get("platform", "?").capitalize())
            st.divider()

        # Transcript
        st.subheader("🎙️ Extracted Transcript")
        if transcript:
            st.text_area("Speech-to-text output", transcript, height=200, disabled=True)
        else:
            st.warning("No transcript extracted.")

        # OCR
        st.subheader("👁️ On-Screen Text (OCR)")
        if ocr_text:
            for line in ocr_text:
                st.code(line)
        else:
            st.info("No on-screen text detected.")

    st.divider()

    # ── Session details (collapsed) ────────────────────────────────────────────
    with st.expander("Session details"):
        st.json({
            "session_id":   data.get("session_id"),
            "video_id":     data.get("video_id"),
            "status":       status,
            "violations":   len(violations),
        })
