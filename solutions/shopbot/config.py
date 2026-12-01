"""Shared clients. Import `langfuse`, `gemini` and `MODEL` from here."""

import os

from dotenv import load_dotenv

load_dotenv()  # must run before get_client() so LANGFUSE_* env vars are visible

from google import genai  # noqa: E402
from langfuse import get_client  # noqa: E402

# get_client() returns a process-wide singleton configured from LANGFUSE_* env vars.
# Under the hood it is an OpenTelemetry tracer: spans are batched and exported in a
# background thread, which is why short scripts must call langfuse.flush() at the end.
langfuse = get_client()

# genai.Client() reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment.
gemini = genai.Client()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
