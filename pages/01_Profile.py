import streamlit as st
from tools.supabase_tool import get_profile, save_profile

st.set_page_config(page_title="Profile", page_icon="👤")
st.title("👤 Student Profile")

COUNTRIES = ["Australia", "United Kingdom", "Germany", "Other European countries",
             "USA", "Turkey", "Pakistan (domestic)", "Other"]
FIELDS = ["Finance", "Accounting", "Financial Management", "Banking and Investment",
          "Business Administration", "Other finance disciplines"]
TARGETS = ["Master's", "MPhil", "PhD", "Other"]
IELTS = ["Not planned", "Planned", "Booked", "Completed"]
FUNDING = ["Fully funded first", "Partially funded is fine", "Any"]

try:
    p = get_profile() or {}
except Exception as e:
    st.error("Could not load profile.")
    st.code(str(e))
    st.stop()


def pick(options, value):
    return options.index(value) if value in options else 0


with st.form("profile_form"):
    full_name = st.text_input("Full name", p.get("full_name") or "")
    nationality = st.text_input("Nationality", p.get("nationality") or "Pakistani")
    university = st.text_input("University", p.get("university") or "")
    degree = st.text_input("Current degree", p.get("degree") or "")
    c1, c2, c3 = st.columns(3)
    cgpa = c1.number_input("CGPA", 0.0, 4.0, float(p.get("cgpa") or 0.0), 0.01)
    semester = c2.number_input("Current semester", 1, 12, int(p.get("current_semester") or 1))
    grad_year = c3.number_input("Graduation year", 2020, 2040, int(p.get("graduation_year") or 2027))
    target = st.selectbox("Target degree", TARGETS, pick(TARGETS, p.get("target_degree")))
    ielts_status = st.selectbox("IELTS status", IELTS, pick(IELTS, p.get("ielts_status")))
    ielts_target = st.number_input("IELTS target band", 0.0, 9.0,
                                   float(p.get("ielts_target") or 6.5), 0.5)
    funding = st.selectbox("Funding preference", FUNDING, pick(FUNDING, p.get("funding_preference")))
    countries = st.multiselect("Preferred countries", COUNTRIES,
                               [c for c in (p.get("preferred_countries") or []) if c in COUNTRIES])
    fields = st.multiselect("Preferred fields", FIELDS,
                            [f for f in (p.get("preferred_fields") or []) if f in FIELDS])
    submitted = st.form_submit_button("💾 Save profile")

if submitted:
    try:
        save_profile({
            "full_name": full_name, "nationality": nationality,
            "university": university, "degree": degree, "cgpa": cgpa,
            "current_semester": int(semester), "graduation_year": int(grad_year),
            "target_degree": target, "ielts_status": ielts_status,
            "ielts_target": ielts_target, "funding_preference": funding,
            "preferred_countries": countries, "preferred_fields": fields,
        })
        st.success("Profile saved ✅")
    except Exception as e:
        st.error("Could not save profile.")
        st.code(str(e))
