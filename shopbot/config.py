"""Lesson 00 - Clients.

Every other exercise imports `langfuse`, `gemini` and `MODEL` from this file.

Run:   uv run python -m shopbot.config
Test:  uv run pytest tests/test_l00_setup.py
Done when: it prints `Langfuse auth: True`.
Solution: solutions/shopbot/config.py
"""

import os

# TODO[L00.1]  Load the .env file. It must happen BEFORE the clients below are created.
#           Why does the order matter?
#           Hint: python-dotenv -> load_dotenv()


# TODO[L00.2]  Create the Langfuse client.
#           Hint: `from langfuse import get_client`. It reads the LANGFUSE_* env vars.
langfuse = None

# TODO[L00.3]  Create the Gemini client.
#           Hint: `from google import genai` -> genai.Client(). It reads GEMINI_API_KEY.
gemini = None

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


if __name__ == "__main__":
    # TODO[L00.4]  Print the result of the Langfuse client's auth check method.
    print("Langfuse auth:", ...)
