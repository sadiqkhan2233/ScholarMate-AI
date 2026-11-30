import streamlit as st
import pandas as pd
from tools.supabase_tool import get_client

st.set_page_config(page_title="Eligible Scholarships", page_icon="✅", layout="wide")
st.title("✅ Eligible Scholarships")
st.caption("The match score is an estimate for ranking. It is NOT an official decision. "
           "Always check the official page.")

try:
    results = get_client().table("eligibility_results").select("*").execute().data
    schol = get_client().table("scholarships").select("*").execute().data
except Exception as e:
    st.error("Could not load data.")
    st.code(str(e))
    st.stop()

if not results:
    st.info("No analysis yet. Run the analysis in Google Colab first.")
    st.stop()

r = pd.DataFrame(results)[["scholarship_id", "eligibility_score", "eligibility_status",
                           "assessment", "missing_info", "score_breakdown"]]
s = pd.DataFrame(schol).rename(columns={"id": "scholarship_id"})
df = r.merge(s, on="scholarship_id")

c1, c2, c3 = st.columns(3)
status_f = c1.selectbox("Result", ["All", "eligible", "potentially_eligible", "ineligible"])
fund_f = c2.selectbox("Funding", ["All", "fully_funded", "partially_funded", "unknown"])
hide_closed = c3.checkbox("Hide closed scholarships", value=True)

if status_f != "All":
    df = df[df["eligibility_status"] == status_f]
if fund_f != "All":
    df = df[df["funding_type"] == fund_f]
if hide_closed:
    df = df[df["status"] != "closed"]

df = df.sort_values("eligibility_score", ascending=False)
st.caption(f"{len(df)} scholarships")

cols = ["eligibility_score", "name", "country", "eligibility_status",
        "funding_type", "deadline", "status", "official_url"]
st.dataframe(df[cols], column_config={
    "eligibility_score": st.column_config.ProgressColumn(
        "Match score", min_value=0, max_value=100, format="%d"),
    "official_url": st.column_config.LinkColumn("Link"),
})

if len(df):
    st.subheader("Details")
    pick = st.selectbox("Choose a scholarship", df["name"].tolist())
    row = df[df["name"] == pick].iloc[0]
    st.text(row["assessment"])
    st.write("Score breakdown:", row["score_breakdown"])
    st.link_button("Open official page", row["official_url"])
