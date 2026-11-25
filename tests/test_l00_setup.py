"""Lesson 00: shopbot/config.py creates the clients correctly."""

import importlib
import inspect

from google import genai
from langfuse import Langfuse


def test_langfuse_client_created():  # L00.2
    cfg = importlib.import_module("shopbot.config")
    assert isinstance(cfg.langfuse, Langfuse), "L00.2: `langfuse` should be get_client()"


def test_gemini_client_created():  # L00.3
    cfg = importlib.import_module("shopbot.config")
    assert isinstance(cfg.gemini, genai.Client), "L00.3: `gemini` should be genai.Client()"


def test_env_loaded_before_clients_are_created():  # L00.1
    src = inspect.getsource(importlib.import_module("shopbot.config"))
    assert "load_dotenv(" in src, "L00.1: call load_dotenv()"
    assert src.index("load_dotenv(") < src.index("get_client("), (
        "L00.1: load_dotenv() must run BEFORE get_client(), or the client sees no keys"
    )
