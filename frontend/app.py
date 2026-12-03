"""Step 8: Streamlit frontend for the CVU Helpdesk.

Start the API first, then run from the project folder:
    streamlit run frontend/app.py
"""
import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
CATEGORIES = ["admissions", "fees", "exams", "student_life", "academic_policies"]

st.set_page_config(page_title="CVU Helpdesk", page_icon="🎓", layout="wide")


def call(method, path, **kwargs):
    """Call the API and return (json, error_message)."""
    headers = {"X-API-Key": st.session_state.get("api_key", "")}
    try:
        r = requests.request(method, f"{API_URL}{path}", headers=headers, timeout=300, **kwargs)
    except requests.RequestException:
        return None, "Cannot reach the API. Is the backend running?"
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail")
        except ValueError:
            detail = r.text
        return None, f"Error {r.status_code}: {detail}"
    return r.json(), None


# ------------------------------- sidebar -----------------------------------
with st.sidebar:
    st.header("🔑 Login")
    st.session_state["api_key"] = st.text_input("API key", type="password",
                                                help="Student or staff key from your .env")
    health, err = call("GET", "/health")
    if err:
        st.error(err)
    else:
        st.success(f"API ok · model: {health['llm_model']} · Ollama: {health['ollama']}")

    st.header("⚙️ Retrieval settings")
    method = st.radio("Retrieval mode", ["hybrid", "dense", "bm25"], horizontal=True)
    top_k = st.slider("Top-k", 1, 10, 3)
    min_rel = st.slider("Minimum relevance", 0.0, 1.0, 0.30, 0.05)
    categories = st.multiselect("Categories", CATEGORIES)
    src_data, _ = call("GET", "/sources")
    source_names = [s["filename"] for s in src_data["sources"]] if src_data else []
    sources = st.multiselect("Documents", source_names)
    current_only = st.checkbox("Only current versions")

st.title("🎓 Crescent Valley University Helpdesk")
tab_ask, tab_sources, tab_upload, tab_metrics = st.tabs(
    ["Ask", "Sources", "Upload", "Metrics"])

# --------------------------------- ask -------------------------------------
with tab_ask:
    question = st.text_area("Your question", max_chars=500,
                            placeholder="e.g. What is the late fee fine per day?")
    if st.button("Ask", type="primary"):
        with st.spinner("Searching documents and writing an answer..."):
            res, err = call("POST", "/ask", json={
                "question": question, "method": method, "top_k": top_k,
                "categories": categories or None, "sources": sources or None,
                "current_only": current_only, "min_relevance": min_rel})
        if err:
            st.error(err)
        else:
            if res["abstained"]:
                st.warning(res["answer"])
            else:
                st.success(res["answer"])
            c1, c2, c3 = st.columns(3)
            c1.metric("Latency", f"{res['latency_ms']/1000:.1f} s")
            c2.metric("Status", res["reason"])
            c3.metric("Chunks used", len(res["retrieved_chunks"]))

            if res["citations"]:
                st.subheader("Citations")
                for c in res["citations"]:
                    st.markdown(f"**[{c['label']}]** `{c['chunk_id']}` · {c['source']}")
                    st.caption(f"“{c['snippet']}”")
            with st.expander("Retrieved chunks"):
                st.table(res["retrieved_chunks"])

# ------------------------------- sources -----------------------------------
with tab_sources:
    if src_data:
        st.write(f"Role: **{src_data['role']}** · {src_data['count']} documents you can access")
        st.dataframe(src_data["sources"], use_container_width=True)
    else:
        st.info("Enter a valid API key to see sources.")

# -------------------------------- upload -----------------------------------
with tab_upload:
    st.caption("Only staff can upload. The backend checks this, not the page.")
    with st.form("upload"):
        f = st.file_uploader("Document", type=["pdf", "docx", "txt", "md", "csv"])
        title = st.text_input("Title")
        cat = st.selectbox("Category", CATEGORIES)
        ver = st.text_input("Version", "1.0")
        eff = st.date_input("Effective date")
        access = st.selectbox("Access level", ["public", "staff"])
        if st.form_submit_button("Upload and index"):
            if not f:
                st.error("Choose a file first.")
            else:
                with st.spinner("Uploading and indexing..."):
                    res, err = call("POST", "/upload",
                                    files={"file": (f.name, f.getvalue())},
                                    data={"title": title, "category": cat, "version": ver,
                                          "effective_date": str(eff), "access_level": access})
                if err:
                    st.error(err)
                else:
                    st.success(f"{res['message']} {res['index']}")

# -------------------------------- metrics ----------------------------------
with tab_metrics:
    m, err = call("GET", "/metrics")
    if err:
        st.info(err)
    else:
        st.json(m)