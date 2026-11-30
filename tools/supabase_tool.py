"""All database work happens here."""
from datetime import datetime, timezone
from supabase import create_client
from config.settings import get_secret

TABLES = ["student_profiles", "scholarships", "eligibility_results",
          "applications", "deadlines"]

_client = None


def get_client():
    global _client
    if _client is None:
        url = get_secret("SUPABASE_URL")
        key = get_secret("SUPABASE_KEY")
        if not url or not key:
            raise ValueError("SUPABASE_URL or SUPABASE_KEY is missing. Check your Secrets.")
        # Clean the URL: remove spaces, quotes and anything after .supabase.co
        url = url.strip().strip('"').strip("'")
        if ".supabase.co" in url:
            url = url.split(".supabase.co")[0] + ".supabase.co"
        key = key.strip().strip('"').strip("'")
        _client = create_client(url, key)
    return _client


def count_rows(table):
    result = get_client().table(table).select("id", count="exact").limit(1).execute()
    return result.count or 0


# ---------- Student profile ----------
def get_profile():
    result = (get_client().table("student_profiles").select("*")
              .order("created_at").limit(1).execute())
    return result.data[0] if result.data else None


def save_profile(data):
    data = dict(data)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    existing = get_profile()
    if existing:
        get_client().table("student_profiles").update(data).eq("id", existing["id"]).execute()
    else:
        get_client().table("student_profiles").insert(data).execute()


# ---------- Scholarships ----------
def save_scholarships(rows):
    """Saves scholarships. Same official_url is updated, not duplicated."""
    if not rows:
        return 0
    get_client().table("scholarships").upsert(rows, on_conflict="official_url").execute()
    return len(rows)


def get_scholarships():
    return get_client().table("scholarships").select("*").execute().data


# ---------- Eligibility ----------
def save_eligibility(rows):
    """One result per student + scholarship. Running again updates, not duplicates."""
    if not rows:
        return 0
    get_client().table("eligibility_results").upsert(
        rows, on_conflict="student_id,scholarship_id").execute()
    return len(rows)


# ---------- Documents ----------
def save_document(row):
    get_client().table("documents").insert(row).execute()


def list_documents(student_id):
    return (get_client().table("documents").select("*")
            .eq("student_id", student_id).order("created_at", desc=True)
            .execute().data)


def delete_document(doc_id):
    get_client().table("documents").delete().eq("id", doc_id).execute()


# ---------- Applications ----------
def get_applications(student_id):
    return (get_client().table("applications").select("*")
            .eq("student_id", student_id).order("created_at", desc=True)
            .execute().data)


def start_application(student_id, scholarship_id):
    existing = (get_client().table("applications").select("id")
                .eq("student_id", student_id).eq("scholarship_id", scholarship_id)
                .execute().data)
    if existing:
        return existing[0]["id"]
    created = get_client().table("applications").insert({
        "student_id": student_id, "scholarship_id": scholarship_id,
        "application_status": "Planned"}).execute().data
    return created[0]["id"]


def update_application(app_id, fields):
    fields = dict(fields)
    fields["updated_at"] = datetime.now(timezone.utc).isoformat()
    get_client().table("applications").update(fields).eq("id", app_id).execute()


def save_fill_report(student_id, scholarship_id, report):
    app_id = start_application(student_id, scholarship_id)
    update_application(app_id, {"fill_report": report})


# ---------- Deadlines and logs ----------
def sync_deadlines():
    """Copies scholarship deadlines into the deadlines table. Returns how many changed."""
    client = get_client()
    existing = {d["scholarship_id"]: d for d in client.table("deadlines").select("*").execute().data}
    new_rows, changed = [], 0
    for s in get_scholarships():
        if not s.get("deadline"):
            continue
        d = existing.get(s["id"])
        if d is None:
            new_rows.append({"scholarship_id": s["id"], "deadline_date": s["deadline"],
                             "reminder_sent": False})
        elif str(d.get("deadline_date")) != s["deadline"]:
            client.table("deadlines").update(
                {"deadline_date": s["deadline"], "reminder_sent": False}).eq("id", d["id"]).execute()
            changed += 1
    if new_rows:
        client.table("deadlines").insert(new_rows).execute()
    return changed + len(new_rows)


def mark_expired():
    """Marks scholarships with a passed deadline as closed. Returns how many changed."""
    from datetime import date
    result = (get_client().table("scholarships").update({"status": "closed"})
              .lt("deadline", date.today().isoformat()).neq("status", "closed").execute())
    return len(result.data or [])


def log_agent(agent, message):
    try:
        get_client().table("agent_logs").insert(
            {"agent": agent, "message": str(message)[:500]}).execute()
    except Exception:
        pass
