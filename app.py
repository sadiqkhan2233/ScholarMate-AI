import streamlit as st
from tools.supabase_tool import count_rows, TABLES

st.set_page_config(page_title="ScholarMate AI", page_icon="🎓", layout="wide")

st.title("🎓 ScholarMate AI")
st.caption("Find international and Pakistani scholarships, check eligibility and track deadlines.")

st.subheader("Database status")
try:
    cols = st.columns(len(TABLES))
    for col, table in zip(cols, TABLES):
        col.metric(table.replace("_", " ").title(), count_rows(table))
    st.success("Connected to Supabase ✅")
except Exception as e:
    st.error("Could not connect to Supabase. Check your Secrets.")
    st.code(str(e))

st.info("Use the sidebar to open the Profile page. Scholarship search arrives in Phase 2.")
