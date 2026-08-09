import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOADS_DIR = BASE_DIR / "uploads"
EXPORTS_DIR = BASE_DIR / "exports"

# Load local .env file when running locally
load_dotenv(BASE_DIR / ".env")

UPLOADS_DIR.mkdir(exist_ok=True)
EXPORTS_DIR.mkdir(exist_ok=True)


def get_groq_api_key() -> str:
    """
    Get the Groq API key.

    Priority:
    1. Streamlit Cloud Secrets
    2. Environment variable
    3. Local .env file
    """

    # Streamlit Cloud Secrets
    try:
        api_key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        api_key = ""

    # Environment variable / local .env
    if not api_key:
        api_key = os.getenv("GROQ_API_KEY", "")

    api_key = api_key.strip()

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found. "
            "Add it to Streamlit Cloud Secrets or your local .env file."
        )

    return api_key


def get_groq_model() -> str:
    """
    Get the Groq model name.
    """

    try:
        model = st.secrets.get(
            "GROQ_MODEL",
            "llama-3.3-70b-versatile"
        )
    except Exception:
        model = os.getenv(
            "GROQ_MODEL",
            "llama-3.3-70b-versatile"
        )

    return model.strip()