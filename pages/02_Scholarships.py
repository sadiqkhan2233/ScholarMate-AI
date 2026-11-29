import streamlit as st
import pandas as pd
from tools.supabase_tool import get_client

st.set_page_config(page_title="Scholarships", page_icon="🎓", layout="wide")
st.title("🎓 Scholarship Explorer")

try:
    data = get_client().table("scholarships").select("*").order("deadline").execute().data
except Exception as e:
    st.error("Could not load scholarships.")
    st.code(str(e))
    st.stop()

if not data:
    st.info("No scholarships yet. Run the research in Google Colab first.")
    st.stop()

df = pd.DataFrame(data)

c1, c2, c3 = st.columns(3)
type_f = c1.selectbox("Type", ["All", "international", "domestic"])
fund_f = c2.selectbox("Funding", ["All", "fully_funded", "partially_funded", "unknown"])
status_f = c3.selectbox("Status", ["All", "open", "upcoming", "closed", "unknown"])
search = st.text_input("Search by name or country")

if type_f != "All":
    df = df[df["scholarship_type"] == type_f]
if fund_f != "All":
    df = df[df["funding_type"] == fund_f]
if status_f != "All":
    df = df[df["status"] == status_f]
if search:
    mask = (df["name"].str.contains(search, case=False, na=False)
            | df["country"].str.contains(search, case=False, na=False))
    df = df[mask]

st.caption(f"{len(df)} scholarships found. Always check the official page before applying.")
cols = ["name", "country", "university", "funding_type", "deadline",
        "status", "last_verified", "official_url"]
st.dataframe(df[cols], column_config={
    "official_url": st.column_config.LinkColumn("Link")})
