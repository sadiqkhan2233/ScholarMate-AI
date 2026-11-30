"""Agent 7: Notification Agent. Builds the scholarship report."""
from datetime import date, datetime, timedelta
from tools.supabase_tool import get_client, get_profile, get_scholarships, get_applications


def _days_left(deadline):
    return (datetime.strptime(deadline, "%Y-%m-%d").date() - date.today()).days


def build_report():
    """Returns (report_text, urgent_count). report_text is None if nothing to report."""
    profile = get_profile()
    if not profile:
        return None, 0

    schol = {s["id"]: s for s in get_scholarships()}
    apps = get_applications(profile["id"])
    tracked = {a["scholarship_id"] for a in apps}
    elig = {r["scholarship_id"]: r for r in
            get_client().table("eligibility_results")
            .select("scholarship_id,eligibility_status,eligibility_score")
            .eq("student_id", profile["id"]).execute().data}

    urgent = 0

    # 1. Applications you are tracking
    mine = []
    for a in apps:
        if a.get("application_status") in ("Submitted", "Result received"):
            continue
        s = schol.get(a["scholarship_id"])
        if not s or not s.get("deadline"):
            continue
        d = _days_left(s["deadline"])
        if 0 <= d <= 30:
            mine.append((d, f"- {s['name']}: {d} days left ({s['deadline']}) - "
                            f"status: {a.get('application_status')}\n  {s['official_url']}"))
            if d <= 7:
                urgent += 1

    # 2. Eligible scholarships closing soon that you are not tracking
    soon = []
    for sid, s in schol.items():
        if sid in tracked or s.get("status") == "closed" or not s.get("deadline"):
            continue
        r = elig.get(sid)
        if not r or r.get("eligibility_status") not in ("eligible", "potentially_eligible"):
            continue
        d = _days_left(s["deadline"])
        if 0 <= d <= 14:
            soon.append((d, f"- {s['name']}: {d} days left ({s['deadline']}) - "
                            f"match score {r.get('eligibility_score')}\n  {s['official_url']}"))
            if d <= 7:
                urgent += 1

    # 3. New scholarships found in the last 7 days
    cutoff = (date.today() - timedelta(days=7)).isoformat()
    new = [f"- {s['name']} ({s.get('country') or '?'})\n  {s['official_url']}"
           for s in schol.values() if (s.get("created_at") or "")[:10] >= cutoff][:10]

    if not (mine or soon or new):
        return None, 0

    parts = ["ScholarMate AI - your scholarship update\n"]
    if mine:
        parts.append("YOUR APPLICATIONS (next 30 days)\n" + "\n".join(t for _, t in sorted(mine)))
    if soon:
        parts.append("ELIGIBLE, CLOSING SOON (next 14 days)\n" + "\n".join(t for _, t in sorted(soon)))
    if new:
        parts.append("NEW THIS WEEK\n" + "\n".join(new))
    parts.append("Match scores are estimates. Always check the official page before applying. "
                 "ScholarMate never submits applications for you.")
    return "\n\n".join(parts), urgent
