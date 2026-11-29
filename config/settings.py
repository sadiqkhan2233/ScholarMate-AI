"""Reads secret keys safely.
On Streamlit Cloud -> reads from Streamlit Secrets.
In Google Colab   -> reads from environment variables."""
import os


def get_secret(name):
    try:
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name)
