"""SOLUTION - Lesson 04: Prompt management.

Concepts:
  - Prompts live in Langfuse, versioned (1, 2, 3, ...) like commits.
  - Labels point at versions: "production", "staging", or your own. "latest" is automatic.
    Your code asks for a label, so moving a label in the UI changes behaviour with
    no deploy. Rolling back = moving the label back.
  - Variables: {{store_name}} in the text, filled with prompt.compile(store_name=...).
  - Config: arbitrary JSON stored with the version (here: model + temperature),
    so a prompt change can also change model settings.
  - Linking: passing the prompt to a generation records which version produced it.
    Prompts -> shopbot-system -> Metrics then shows latency/cost/scores per version.

Run:  uv run python -m solutions.course.04_prompt_management.exercise
Then: Prompts -> shopbot-system. Look at both versions and their labels, then the
      "Linked generations" for each. Try editing the prompt in the UI, give the new
      version the "production" label, and re-run exercise 02 (no code change needed).
"""

import os

os.environ.setdefault("SHOPBOT_IMPL", "solutions")  # use the solution app


from langfuse import propagate_attributes

from shopbot.agent import run_agent
from shopbot.config import langfuse
from shopbot.content.prompt_texts import (
    JUDGE_PROMPT,
    JUDGE_PROMPT_CONFIG,
    JUDGE_PROMPT_NAME,
    SYSTEM_PROMPT_CONFIG,
    SYSTEM_PROMPT_NAME,
    SYSTEM_PROMPT_V1,
    SYSTEM_PROMPT_V2,
)


def find_version_with_text(name: str, text: str) -> int | None:
    """Return the version of prompt `name` whose text equals `text`, if any.
    Keeps this script idempotent: re-running won't add duplicate versions."""
    try:
        latest = langfuse.get_prompt(name, label="latest", cache_ttl_seconds=0)
    except Exception:
        return None  # prompt doesn't exist yet
    for version in range(latest.version, 0, -1):
        try:
            p = langfuse.get_prompt(name, version=version, cache_ttl_seconds=0)
        except Exception:
            continue
        if p.prompt == text:
            return version
    return None


def ensure_prompt(name: str, text: str, labels: list[str], config: dict, message: str) -> int:
    """Create a version only if this exact text doesn't exist yet (keeps re-runs clean)."""
    existing = find_version_with_text(name, text)
    if existing:
        print(f"  {name}: text already exists as version {existing}, skipping")
        return existing
    created = langfuse.create_prompt(
        name=name,
        type="text",  # "chat" prompts (list of role/content messages) work the same way
        prompt=text,
        labels=labels,
        config=config,
        commit_message=message,
    )
    print(f"  {name}: created version {created.version} with labels {labels}")
    return created.version


def main():
    print("1) Seeding prompts")
    ensure_prompt(
        SYSTEM_PROMPT_NAME, SYSTEM_PROMPT_V1, ["production"], SYSTEM_PROMPT_CONFIG, "v1: minimal instructions"
    )
    ensure_prompt(
        SYSTEM_PROMPT_NAME,
        SYSTEM_PROMPT_V2,
        ["staging"],
        SYSTEM_PROMPT_CONFIG,
        "v2: explicit tool-use and grounding rules",
    )
    ensure_prompt(JUDGE_PROMPT_NAME, JUDGE_PROMPT, ["production"], JUDGE_PROMPT_CONFIG, "judge v1")

    print("\n2) Fetching by label and by version")
    prod = langfuse.get_prompt(SYSTEM_PROMPT_NAME, label="production", cache_ttl_seconds=0)
    staging = langfuse.get_prompt(SYSTEM_PROMPT_NAME, label="staging", cache_ttl_seconds=0)
    v1 = langfuse.get_prompt(SYSTEM_PROMPT_NAME, version=1)
    print(f"  production -> v{prod.version}, staging -> v{staging.version}, version=1 -> v{v1.version}")
    print(f"  variables in staging prompt: {staging.variables}")
    print(f"  config: {staging.config}")
    print("  compiled staging prompt:\n")
    print("    " + staging.compile(store_name="Acme Gadgets").replace("\n", "\n    "))

    print("\n3) Same question, both prompt versions (each generation is linked to its version)")
    question = "What's your return policy for headphones?"
    for label in ["production", "staging"]:
        with propagate_attributes(tags=["lesson-04", f"prompt-{label}"], trace_name="prompt-compare"):
            result = run_agent(question, prompt_label=label)
        print(f"\n  [{label}] tools={result['tools_called']}\n  {result['answer']}")

    langfuse.flush()
    print("\nNext: Prompts -> shopbot-system. Compare versions, check 'Linked generations'.")


if __name__ == "__main__":
    main()
