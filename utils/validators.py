"""Checks and cleans scholarship data before saving."""
from datetime import date, datetime

STATUSES = {"open", "closed", "upcoming", "unknown"}
FUNDING = {"fully_funded", "partially_funded", "unknown"}


def parse_date(value):
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%B %d, %Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            pass
    return None


def _text(raw, key):
    value = raw.get(key)
    if value is None or str(value).strip().lower() in ("", "null", "none"):
        return None
    return str(value).strip()


def clean_scholarship(raw, page_url, scholarship_type):
    name = _text(raw, "name")
    if not name or not page_url.startswith("http"):
        return None

    deadline = parse_date(_text(raw, "deadline"))
    opening = parse_date(_text(raw, "opening_date"))

    status = (_text(raw, "status") or "unknown").lower()
    if status not in STATUSES:
        status = "unknown"
    if deadline and deadline < date.today():
        status = "closed"
    if status == "open" and not deadline:
        status = "unknown"  # cannot confirm without a deadline

    funding = (_text(raw, "funding_type") or "unknown").lower()
    if funding not in FUNDING:
        funding = "unknown"

    try:
        min_cgpa = float(raw.get("min_cgpa")) if _text(raw, "min_cgpa") else None
    except (TypeError, ValueError):
        min_cgpa = None

    return {
        "name": name,
        "country": _text(raw, "country"),
        "university": _text(raw, "university"),
        "degree": _text(raw, "degree"),
        "field": _text(raw, "field"),
        "funding_type": funding,
        "funding_coverage": _text(raw, "funding_coverage"),
        "eligibility": _text(raw, "eligibility"),
        "nationality_requirement": _text(raw, "nationality_requirement"),
        "min_cgpa": min_cgpa,
        "ielts_requirement": _text(raw, "ielts_requirement"),
        "opening_date": opening.isoformat() if opening else None,
        "deadline": deadline.isoformat() if deadline else None,
        "official_url": page_url,
        "source_url": page_url,
        "status": status,
        "scholarship_type": scholarship_type,
        "last_verified": date.today().isoformat(),
    }
