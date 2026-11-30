import streamlit as st
from datetime import date
from tools.supabase_tool import (get_client, get_profile, get_scholarships,
                                 get_applications, start_application, update_application)

st.set_page_config(page_title="Applications", page_icon="📝", layout="wide")
st.title("📝 Application Management")
st.caption("This app never submits anything. You always submit applications yourself.")

STATUSES = ["Planned", "In progress", "Ready for review", "Submitted", "Result received"]

profile = get_profile()
if not profile:
    st.warning("Please save your profile first (Profile page).")
    st.stop()

try:
    scholarships = get_scholarships()
    apps = get_applications(profile["id"])
    elig = {r["scholarship_id"]: r.get("missing_info") for r in
            get_client().table("eligibility_results").select("scholarship_id,missing_info")
            .eq("student_id", profile["id"]).execute().data}
except Exception as e:
    st.error("Could not load data.")
    st.code(str(e))
    st.stop()

by_id = {s["id"]: s for s in scholarships}

st.subheader("Start tracking a scholarship")
if scholarships:
    pick = st.selectbox("Scholarship", range(len(scholarships)),
                        format_func=lambda i: f'{scholarships[i]["name"]} ({scholarships[i].get("country") or "?"})')
    if st.button("➕ Start application"):
        start_application(profile["id"], scholarships[pick]["id"])
        st.rerun()
else:
    st.info("No scholarships yet. Run the research first.")

st.subheader("My applications")
if not apps:
    st.info("No applications yet.")

for a in apps:
    s = by_id.get(a["scholarship_id"], {})
    with st.expander(f'{s.get("name", "Unknown")} - {a.get("application_status")}'):
        st.write(f'Deadline: {s.get("deadline") or "unknown"}  |  '
                 f'Funding: {s.get("funding_type") or "unknown"}')
        if s.get("official_url"):
            st.link_button("Open official page", s["official_url"])

        current = a.get("application_status")
        status = st.selectbox("Status", STATUSES,
                              index=STATUSES.index(current) if current in STATUSES else 0,
                              key=f'st{a["id"]}')
        notes = st.text_area("Notes", a.get("notes") or "", key=f'nt{a["id"]}')

        c1, c2 = st.columns(2)
        if c1.button("💾 Save", key=f'sv{a["id"]}'):
            update_application(a["id"], {"application_status": status, "notes": notes})
            st.success("Saved ✅")
        if c2.button("✅ I submitted this myself", key=f'sb{a["id"]}'):
            update_application(a["id"], {"application_status": "Submitted",
                                         "submission_date": date.today().isoformat()})
            st.rerun()

        if elig.get(a["scholarship_id"]):
            st.write("**Still needed (from eligibility check):**", elig[a["scholarship_id"]])

        report = a.get("fill_report")
        if report:
            st.write("**Form preparation report**")
            for b in report.get("blockers", []):
                st.warning(b)
            if report.get("filled"):
                st.write("Filled for you:", ", ".join(
                    f'{x["field"]} = {x["value"]}' for x in report["filled"]))
            if report.get("needs_you"):
                st.write("You must complete:", "; ".join(report["needs_you"]))
            st.caption(f'Checked: {report.get("checked_at")}')
