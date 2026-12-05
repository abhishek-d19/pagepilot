"""Streamlit web UI for PagePilot."""

import json
import subprocess
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from src.duplicates import find_duplicates
from src.preview import generate_preview
from src.qa import run_qa
from src.tag_llm import tag_chapter
from src.to_xml import export_xml

SAMPLE_RAW_PATH = Path("data/raw/chapter_raw.txt")
SAMPLE_JSON_PATH = Path("data/tagged/chapter.json")
INDESIGN_PDF_PATH = Path("output/indesign_output.pdf")
INDESIGN_LOG_PATH = Path("reports/indesign_log.txt")
EVAL_REPORT_PATH = Path("eval/results/eval_report.md")
EVAL_RESULTS_PATH = Path("eval/results/eval_results.json")

st.set_page_config(page_title="PagePilot", layout="wide")
st.title("PagePilot")
st.caption("Raw manuscript to print-ready InDesign page, automatically.")

tab_pipeline, tab_eval = st.tabs(["Pipeline", "Model evaluation"])

with tab_pipeline:
    # --- Input selection ---
    col_up, col_btn = st.columns([3, 1])
    with col_up:
        uploaded_file = st.file_uploader("Upload a raw manuscript (.txt)", type=["txt"])
    with col_btn:
        st.write("")
        st.write("")
        if st.button("Use sample chapter", use_container_width=True):
            st.session_state["use_sample"] = True

    if uploaded_file is not None:
        st.session_state["use_sample"] = False

    use_sample = st.session_state.get("use_sample", False)
    if uploaded_file is not None:
        st.info(f"Loaded uploaded file: `{uploaded_file.name}`")
    elif use_sample:
        st.info(f"Loaded sample chapter: `{SAMPLE_RAW_PATH}`")

    use_cache = st.checkbox(
        "Use cached AI result (no API key needed, sample chapter only)",
        value=True,
    )

    # --- Run Pipeline ---
    if st.button("Run PagePilot", type="primary"):
        if uploaded_file is None and not use_sample:
            st.warning("Please upload a .txt manuscript or click 'Use sample chapter' first.")
        elif use_cache and uploaded_file is not None:
            st.error(
                "Cached mode is only available for the sample chapter. Uncheck the box to run Gemini live on your uploaded file."
            )
        else:
            try:
                start = time.perf_counter()
                if uploaded_file is not None:
                    run_dir = Path("output/ui_run")
                    run_dir.mkdir(parents=True, exist_ok=True)
                    raw_path = run_dir / "input_raw.txt"
                    raw_path.write_text(uploaded_file.getvalue().decode("utf-8"), encoding="utf-8")
                    json_path = run_dir / "chapter.json"
                    xml_path = run_dir / "chapter.xml"
                    report_path = run_dir / "qa_report.md"
                    preview_path = run_dir / "preview.html"
                else:
                    raw_path = SAMPLE_RAW_PATH
                    json_path = SAMPLE_JSON_PATH
                    xml_path = Path("data/xml/chapter.xml")
                    report_path = Path("reports/qa_report.md")
                    preview_path = Path("output/preview.html")

                with st.spinner("Running PagePilot pipeline..."):
                    chapter = tag_chapter(raw_path=raw_path, out_path=json_path, use_cache=use_cache)
                    issues = run_qa(chapter, assets_dir=Path("data/assets"), report_path=report_path)
                    dup_pairs, dup_available = find_duplicates(chapter)
                    export_xml(chapter, out_path=xml_path)
                    generate_preview(chapter, issues=issues, out_path=preview_path)

                elapsed = time.perf_counter() - start
                st.session_state["last_run"] = {
                    "title": chapter.title,
                    "items_count": len(chapter.items),
                    "errors": sum(1 for i in issues if i.severity == "ERROR"),
                    "warnings": sum(1 for i in issues if i.severity == "WARNING"),
                    "elapsed": elapsed,
                    "issues": [
                        {"Severity": i.severity, "Item ID": i.item_id, "Message": i.message}
                        for i in issues
                    ],
                    "dup_available": dup_available,
                    "duplicates": [
                        {
                            "Pair IDs": f"{p.item_a} & {p.item_b}",
                            "Similarity": f"{p.similarity:.2f}",
                            "Type": p.kind,
                        }
                        for p in dup_pairs
                    ],
                    "json_bytes": json_path.read_bytes(),
                    "xml_bytes": xml_path.read_bytes(),
                    "qa_bytes": report_path.read_bytes(),
                    "html_bytes": preview_path.read_bytes(),
                    "html_str": preview_path.read_text(encoding="utf-8"),
                }
            except Exception as exc:
                st.error(f"Pipeline failed: {exc}")

    # --- Display Results ---
    res = st.session_state.get("last_run")
    if res:
        st.subheader(f"Results — {res['title']}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Items", res["items_count"])
        m2.metric("Errors", res["errors"])
        m3.metric("Warnings", res["warnings"])
        m4.metric("Elapsed", f"{res['elapsed']:.2f}s")

        col_qa, col_dup = st.columns(2)
        with col_qa:
            st.markdown("#### QA Issues")
            if res["issues"]:
                st.table(res["issues"])
            else:
                st.success("No QA issues found!")
        with col_dup:
            st.markdown("#### Possible duplicates")
            if not res.get("dup_available", False):
                st.info("`sentence-transformers` not installed; duplicate check skipped.")
            elif res.get("duplicates"):
                st.table(res["duplicates"])
            else:
                st.success("No near-duplicate pairs found.")

        st.markdown("#### Downloads")
        d1, d2, d3, d4 = st.columns(4)
        d1.download_button("Download chapter.json", res["json_bytes"], file_name="chapter.json", mime="application/json")
        d2.download_button("Download chapter.xml", res["xml_bytes"], file_name="chapter.xml", mime="application/xml")
        d3.download_button("Download qa_report.md", res["qa_bytes"], file_name="qa_report.md", mime="text/markdown")
        d4.download_button("Download preview.html", res["html_bytes"], file_name="preview.html", mime="text/html")

        st.markdown("#### Book Preview")
        components.html(res["html_str"], height=800, scrolling=True)

    # --- Optional InDesign Section ---
    st.divider()
    st.subheader("InDesign")
    st.caption("Note: Requires Adobe InDesign to be open on this local Mac.")

    if st.button("Run InDesign Export (./run_indesign.sh)"):
        with st.spinner("Running ./run_indesign.sh..."):
            proc = subprocess.run(["./run_indesign.sh"], capture_output=True, text=True)
            if proc.returncode == 0:
                st.success("InDesign export completed!")
            else:
                st.error(f"InDesign export failed (exit {proc.returncode}):\n{proc.stderr or proc.stdout}")

    if INDESIGN_LOG_PATH.exists():
        with st.expander("InDesign Log (reports/indesign_log.txt)", expanded=False):
            st.code(INDESIGN_LOG_PATH.read_text(encoding="utf-8"), language="text")

    if INDESIGN_PDF_PATH.exists():
        st.download_button(
            "Download indesign_output.pdf",
            INDESIGN_PDF_PATH.read_bytes(),
            file_name="indesign_output.pdf",
            mime="application/pdf",
        )

with tab_eval:
    st.subheader("Model Evaluation")
    if not EVAL_RESULTS_PATH.exists() or not EVAL_REPORT_PATH.exists():
        st.info(
            "No evaluation results found yet. Verify `eval/gold/*.json` (`\"verified\": true`) and run `python eval/evaluate.py`."
        )
    else:
        eval_data = json.loads(EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
        means = eval_data.get("overall_field_means", {})
        if means:
            st.markdown("#### Per-Field Accuracy / Mean Score")
            st.bar_chart(means)
        st.markdown(EVAL_REPORT_PATH.read_text(encoding="utf-8"))
