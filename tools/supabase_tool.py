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
        _client = create_client(url, key)
    return _client


def count_rows(table):
    result = get_client().table(table).select("id", count="exact").limit(1).execute()
    return result.count or 0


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
