"""Agent 6: Scholarship Tracking Agent."""
from tools.supabase_tool import sync_deadlines, mark_expired


def run_tracking():
    return {"deadlines_synced": sync_deadlines(), "newly_closed": mark_expired()}
