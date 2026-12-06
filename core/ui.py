import streamlit as st


def render_sidebar() -> None:
    documents = st.session_state.get("documents", [])
    observations = st.session_state.get("observations", [])

    with st.sidebar:
        st.markdown("### DPR Pariksha")
        st.caption("Highway DPR Verification Portal")
        st.divider()

        st.page_link("app.py", label="Home", width="stretch")
        st.page_link("pages/1_Upload.py", label="1. Upload", width="stretch")
        st.page_link("pages/2_Validation.py", label="2. Validation", width="stretch")
        st.page_link("pages/3_BOQ_Analysis.py", label="3. BOQ Analysis", width="stretch")
        st.page_link("pages/4_Drawing_Analysis.py", label="4. Drawing Analysis", width="stretch")
        st.page_link("pages/5_AI_Assistant.py", label="5. AI Assistant", width="stretch")
        st.page_link("pages/6_Reports.py", label="6. Reports", width="stretch")

        st.divider()
        st.caption(
            f"**Session:** {len(documents)} doc(s) · "
            f"{len(observations)} observation(s)"
        )
        st.caption(
            "Deterministic prototype checks and local retrieval support human engineering review."
        )
