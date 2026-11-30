"""Agent 2: Eligibility Assessment Agent.
Uses simple rules. Never assumes missing information."""
import re

FIELD_WORDS = ["financ", "account", "bank", "business", "management",
               "econom", "invest", "commerce", "audit"]


def _low(value):
    return str(value or "").lower()


def _numbers(text):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text or "")]


def field_relevance(sch):
    """True = relevant, False = not relevant, None = unknown."""
    field = _low(sch.get("field"))
    if not field:
        return None
    if any(w in field for w in FIELD_WORDS) or "all fields" in field or "any field" in field:
        return True
    return False


def assess(profile, sch):
    passed, failed, missing = [], [], []

    # 1. Nationality
    nat_req = _low(sch.get("nationality_requirement"))
    stem = (_low(profile.get("nationality")) or "pakistani")[:7]
    if not nat_req:
        missing.append("Nationality requirement not found")
    elif stem in nat_req or "all nationalit" in nat_req or "any nationalit" in nat_req \
            or "international" in nat_req:
        passed.append("Nationality accepted")
    else:
        missing.append("Check nationality rules: " + str(sch.get("nationality_requirement")))

    # 2. CGPA
    min_cgpa, cgpa = sch.get("min_cgpa"), profile.get("cgpa")
    if min_cgpa is None:
        missing.append("CGPA requirement not found")
    elif float(min_cgpa) > 4.0:
        missing.append(f"CGPA requirement ({min_cgpa}) uses another scale - check manually")
    elif not cgpa:
        missing.append("Your CGPA is not in your profile")
    elif float(cgpa) >= float(min_cgpa):
        passed.append(f"CGPA {cgpa} meets minimum {min_cgpa}")
    else:
        failed.append(f"CGPA {cgpa} is below the required {min_cgpa}")

    # 3. IELTS
    ielts_txt = _low(sch.get("ielts_requirement"))
    if not ielts_txt:
        missing.append("IELTS requirement not found")
    elif "not required" in ielts_txt or "no ielts" in ielts_txt or "waive" in ielts_txt:
        passed.append("IELTS not required")
    else:
        nums = [n for n in _numbers(ielts_txt) if 4 <= n <= 9]
        need = nums[0] if nums else None
        target = profile.get("ielts_target") or 0
        if profile.get("ielts_status") == "Completed":
            missing.append(f"IELTS needed ({need or 'score not stated'}) - confirm your score meets it")
        elif need and float(target) < need:
            missing.append(f"IELTS {need} needed; your target band is {target}")
        else:
            missing.append(f"IELTS needed ({need or 'score not stated'}) - not taken yet")

    # 4. Degree level
    degree = _low(sch.get("degree"))
    if not degree:
        missing.append("Degree level not found")
    elif "master" in degree or "msc" in degree or "mba" in degree:
        passed.append("Master's level")
    elif any(w in degree for w in ("bachelor", "undergraduate", "phd", "doctor")):
        failed.append(f"Degree level is {sch.get('degree')}, not Master's")
    else:
        missing.append("Degree level unclear: " + str(sch.get("degree")))

    # 5. Field of study
    rel = field_relevance(sch)
    if rel is True:
        passed.append("Field matches finance/business")
    elif rel is False:
        missing.append("Field may not match: " + str(sch.get("field")))
    else:
        missing.append("Field of study not found")

    if failed:
        status, is_eligible = "ineligible", False
    elif missing:
        status, is_eligible = "potentially_eligible", None
    else:
        status, is_eligible = "eligible", True

    lines = [f"✅ {x}" for x in passed] + [f"❌ {x}" for x in failed] \
        + [f"❓ {x}" for x in missing]
    return {"status": status, "is_eligible": is_eligible, "passed": passed,
            "failed": failed, "missing": missing, "text": "\n".join(lines)}
