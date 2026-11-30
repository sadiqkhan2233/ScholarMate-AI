import streamlit as st
import pandas as pd
from config.settings import get_secret
from tools.email_tool import send_email
from tools.supabase_tool import get_client

st.set_page_config(page_title="Settings", page_icon="⚙️", layout="wide")
st.title("⚙️ Settings and Logs")

tab1, tab2 = st.tabs(["Keys and email", "Agent logs"])

with tab1:
    st.write("This only shows whether each key is set. Values are never shown.")
    for name in ["SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "TAVILY_API_KEY",
                 "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "NOTIFY_TO (optional)"]:
        key = name.split(" ")[0]
        st.write("✅" if get_secret(key) else "❌", name)
    if st.button("📧 Send test email"):
        try:
            send_email("ScholarMate AI test", "This is a test email from ScholarMate AI.")
            st.success("Test email sent. Check your inbox (and spam).")
        except Exception as e:
            st.error("Could not send the email.")
            st.code(str(e))

with tab2:
    try:
        logs = (get_client().table("agent_logs").select("*")
                .order("created_at", desc=True).limit(50).execute().data)
        if logs:
            st.dataframe(pd.DataFrame(logs)[["created_at", "agent", "message"]])
        else:
            st.info("No logs yet. They appear after the daily job runs.")
    except Exception as e:
        st.error("Could not load logs.")
        st.code(str(e))
