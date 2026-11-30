import streamlit as st
from datetime import date, datetime
from tools.supabase_tool import get_client, get_profile, get_scholarships, get_applications

st.set_page_config(page_title="ScholarMate AI", page_icon="🎓", layout="wide")

st.title("🎓 ScholarMate AI")
st.caption("Find international and Pakistani scholarships, check eligibility and track deadlines.")

try:
    schol = get_scholarships()
    profile = get_profile()
    apps = get_applications(profile["id"]) if profile else []
    results = (get_client().table("eligibility_results").select("eligibility_status")
               .eq("student_id", profile["id"]).execute().data) if profile else []
except Exception as e:
    st.error("Could not connect to Supabase. Check your Secrets.")
    st.code(str(e))
    st.stop()


def days_left(s):
    return (datetime.strptime(s["deadline"], "%Y-%m-%d").date() - date.today()).days


upcoming = sum(1 for s in schol if s.get("deadline") and s.get("status") != "closed"
               and 0 <= days_left(s) <= 30)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Scholarships discovered", len(schol))
c2.metric("Currently open", sum(1 for s in schol if s.get("status") == "open"))
c3.metric("Fully funded", sum(1 for s in schol if s.get("funding_type") == "fully_funded"))
c4.metric("Deadlines in 30 days", upcoming)

c5, c6, c7, c8 = st.columns(4)
c5.metric("Eligible", sum(1 for r in results if r.get("eligibility_status") == "eligible"))
c6.metric("Potentially eligible",
          sum(1 for r in results if r.get("eligibility_status") == "potentially_eligible"))
c7.metric("Applications in progress",
          sum(1 for a in apps if a.get("application_status") in ("Planned", "In progress", "Ready for review")))
c8.metric("Applications submitted",
          sum(1 for a in apps if a.get("application_status") in ("Submitted", "Result received")))

st.success("Connected to Supabase ✅")
st.info("Use the sidebar to open Profile, Scholarships, Eligible, Documents, "
        "Applications, Deadlines and Settings.")
