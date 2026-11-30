"""Daily job. Runs in GitHub Actions, and can also be run in Colab."""
from datetime import date
from tools.supabase_tool import log_agent
from agents.tracking_agent import run_tracking
from agents.ranking_agent import run_analysis
from agents.notification_agent import build_report
from tools.email_tool import email_ready, send_email


def main():
    try:
        result = run_tracking()
        log_agent("Tracking Agent", f"Deadlines synced: {result['deadlines_synced']}, "
                                    f"newly closed: {result['newly_closed']}")
    except Exception as e:
        log_agent("Tracking Agent", f"ERROR: {e}")

    try:
        summary = run_analysis()
        log_agent("Ranking Agent", f"Re-scored {len(summary)} scholarships")
    except Exception as e:
        log_agent("Ranking Agent", f"ERROR: {e}")

    try:
        report, urgent = build_report()
        if not report:
            log_agent("Notification Agent", "Nothing to report today")
        elif urgent or date.today().weekday() == 0:  # urgent items, or Monday summary
            if email_ready():
                send_email("ScholarMate AI - your scholarship update", report)
                log_agent("Notification Agent", f"Email sent ({urgent} urgent items)")
            else:
                log_agent("Notification Agent", "Email not set up - report not sent")
        else:
            log_agent("Notification Agent", "No urgent items - no email today")
    except Exception as e:
        log_agent("Notification Agent", f"ERROR: {e}")


if __name__ == "__main__":
    main()
