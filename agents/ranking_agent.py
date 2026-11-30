"""Agent 3: Scholarship Ranking Agent.
The score is an ESTIMATE for sorting. It is not an official decision."""
from datetime import date, datetime, timezone
from agents.eligibility_agent import assess, field_relevance
from tools.supabase_tool import get_profile, get_scholarships, save_eligibility

EUROPE = {"germany", "france", "netherlands", "sweden", "norway", "finland",
          "denmark", "italy", "spain", "austria", "switzerland", "ireland",
          "belgium", "poland", "hungary", "czech republic", "portugal", "greece"}
ALIASES = {"uk": "united kingdom", "u.k.": "united kingdom", "britain": "united kingdom",
           "united states": "usa", "us": "usa", "united states of america": "usa",
           "turkiye": "turkey", "türkiye": "turkey"}


def _country(value):
    c = str(value or "").strip().lower()
    return ALIASES.get(c, c)


def score(profile, sch, a):
    b = {}

    # Eligibility (40)
    if a["status"] == "eligible":
        b["eligibility"] = 40
    elif a["status"] == "potentially_eligible":
        b["eligibility"] = max(10, 30 - 4 * len(a["missing"]))
    else:
        b["eligibility"] = 0

    # Funding (25)
    b["funding"] = {"fully_funded": 25, "partially_funded": 12}.get(sch.get("funding_type"), 5)

    # Field (15)
    rel = field_relevance(sch)
    b["field"] = 15 if rel is True else (2 if rel is False else 7)

    # Country preference (10)
    prefs = {_country(c) for c in (profile.get("preferred_countries") or [])}
    country = _country(sch.get("country"))
    if sch.get("scholarship_type") == "domestic" and "pakistan (domestic)" in prefs:
        b["country"] = 10
    elif country and country in prefs:
        b["country"] = 10
    elif country in EUROPE and "other european countries" in prefs:
        b["country"] = 10
    else:
        b["country"] = 3

    # Deadline (10)
    deadline, status = sch.get("deadline"), sch.get("status")
    if status == "closed":
        b["deadline"] = 0
    elif deadline:
        days = (datetime.strptime(deadline, "%Y-%m-%d").date() - date.today()).days
        b["deadline"] = 0 if days < 0 else (5 if days < 7 else (8 if days < 30 else 10))
    elif status == "upcoming":
        b["deadline"] = 8
    else:
        b["deadline"] = 3

    return sum(b.values()), b


def run_analysis():
    profile = get_profile()
    if not profile:
        raise ValueError("Please save your profile first (Profile page).")

    rows, summary = [], []
    for sch in get_scholarships():
        a = assess(profile, sch)
        total, breakdown = score(profile, sch, a)
        rows.append({
            "student_id": profile["id"],
            "scholarship_id": sch["id"],
            "eligibility_score": total,
            "is_eligible": a["is_eligible"],
            "eligibility_status": a["status"],
            "assessment": a["text"],
            "missing_info": "; ".join(a["missing"]) or None,
            "score_breakdown": breakdown,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        summary.append({"name": sch["name"], "score": total, "status": a["status"]})
    save_eligibility(rows)
    summary.sort(key=lambda x: x["score"], reverse=True)
    return summary
