import streamlit as st
from tools.supabase_tool import (get_profile, get_scholarships, save_document,
                                 list_documents, delete_document)
from tools.document_tool import extract_text, build_docx
from agents.document_agent import generate_document, DOC_TYPES

st.set_page_config(page_title="Documents", page_icon="📄", layout="wide")
st.title("📄 Documents")

profile = get_profile()
if not profile:
    st.warning("Please save your profile first (Profile page).")
    st.stop()

tab1, tab2, tab3 = st.tabs(["Upload", "Generate", "My documents"])

# ---------- Upload ----------
with tab1:
    st.write("Upload your CV, transcript or certificates (PDF or Word). "
             "Only the text is saved, not the original file.")
    kind = st.selectbox("Type", ["cv", "transcript", "certificate", "other"])
    file = st.file_uploader("Choose a file", type=["pdf", "docx"])
    if file and st.button("Save document"):
        try:
            text = extract_text(file.getvalue(), file.name)
            if not text.strip():
                st.error("No text found. Scanned PDFs are not supported yet.")
            else:
                save_document({"student_id": profile["id"], "doc_type": kind,
                               "source": "uploaded", "file_name": file.name,
                               "content_text": text})
                st.success(f"Saved {file.name} ✅")
        except Exception as e:
            st.error("Could not save the document.")
            st.code(str(e))

# ---------- Generate ----------
with tab2:
    try:
        uploaded = [d for d in list_documents(profile["id"]) if d["source"] == "uploaded"]
        scholarships = get_scholarships()
    except Exception as e:
        st.error("Could not load data.")
        st.code(str(e))
        st.stop()

    items = [("General (no specific scholarship)", None)]
    for s in scholarships:
        items.append((f'{s["name"]} ({s.get("country") or "?"})', s))
    pick = st.selectbox("Scholarship", range(len(items)), format_func=lambda i: items[i][0])
    scholarship = items[pick][1]

    doc_type = st.selectbox("Document", list(DOC_TYPES), format_func=lambda k: DOC_TYPES[k])
    used = st.multiselect(
        "Use these uploaded documents", range(len(uploaded)),
        format_func=lambda i: f'{uploaded[i]["doc_type"]}: {uploaded[i]["file_name"]}')
    notes = st.text_area("Extra TRUE facts (achievements, projects, goals). "
                         "Only add things that are real.")

    if st.button("✨ Generate draft"):
        with st.spinner("Writing your draft..."):
            try:
                st.session_state["draft"] = generate_document(
                    doc_type, profile, scholarship,
                    [uploaded[i]["content_text"] for i in used], notes)
                st.session_state["draft_meta"] = (
                    doc_type, scholarship["id"] if scholarship else None)
            except Exception as e:
                st.error("Could not generate the draft.")
                st.code(str(e))

    if "draft" in st.session_state:
        st.warning("Read carefully. Replace every [ADD: ...] with real information. "
                   "Do not use anything you cannot prove.")
        text = st.text_area("Draft (you can edit it)", st.session_state["draft"], height=420)
        meta_type, meta_sch = st.session_state["draft_meta"]
        c1, c2 = st.columns(2)
        if c1.button("💾 Save draft"):
            try:
                save_document({"student_id": profile["id"], "scholarship_id": meta_sch,
                               "doc_type": meta_type, "source": "generated",
                               "file_name": DOC_TYPES[meta_type], "content_text": text})
                st.success("Draft saved ✅")
            except Exception as e:
                st.error("Could not save.")
                st.code(str(e))
        c2.download_button("⬇️ Download Word file", build_docx(text),
                           file_name=f"{meta_type}.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

# ---------- My documents ----------
with tab3:
    try:
        docs = list_documents(profile["id"])
    except Exception as e:
        st.error("Could not load documents.")
        st.code(str(e))
        st.stop()
    if not docs:
        st.info("No documents yet.")
    for d in docs:
        label = f'{d["source"]} | {d["doc_type"]} | {d.get("file_name") or ""}'
        with st.expander(label):
            st.text((d.get("content_text") or "")[:3000])
            if st.button("🗑️ Delete", key=d["id"]):
                delete_document(d["id"])
                st.rerun()
