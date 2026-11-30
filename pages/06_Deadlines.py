import streamlit as st
import pandas as pd
from datetime import date, datetime
from tools.supabase_tool import get_profile, get_scholarships, get_applications

st.set_page_config(page_title="Deadlines", page_icon="📅", layout="wide")
st.title("📅 Deadline Calendar")

try:
    schol = get_scholarships()
    profile = get_profile()
    tracked = {a["scholarship_id"] for a in get_applications(profile["id"])} if profile else set()
except Exception as e:
    st.error("Could not load data.")
    st.code(str(e))
    st.stop()

show_past = st.checkbox("Show past deadlines", value=False)

rows, unknown = [], 0
for s in schol:
    if not s.get("deadline"):
        unknown += 1
        continue
    days = (datetime.strptime(s["deadline"], "%Y-%m-%d").date() - date.today()).days
    if days < 0 and not show_past:
        continue
    rows.append({"Days left": days, "Scholarship": s["name"], "Deadline": s["deadline"],
                 "Country": s.get("country"), "Tracked": "✅" if s["id"] in tracked else "",
                 "Status": s.get("status"), "Link": s["official_url"]})

c1, c2, c3 = st.columns(3)
c1.metric("Due in 7 days", sum(1 for r in rows if 0 <= r["Days left"] <= 7))
c2.metric("Due in 30 days", sum(1 for r in rows if 0 <= r["Days left"] <= 30))
c3.metric("Deadline unknown", unknown)

if rows:
    df = pd.DataFrame(rows).sort_values("Days left")
    st.dataframe(df, column_config={"Link": st.column_config.LinkColumn("Link")})
else:
    st.info("No upcoming deadlines found.")
st.caption("Deadlines come from the pages we found. Always confirm on the official website.")
