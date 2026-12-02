"""Lesson 04 - Prompt management.

You'll learn: versions, labels, variables ({{store_name}}), config, linking a
prompt version to the generations it produced, and fallbacks.

Run:  uv run python -m course.04_prompt_management.exercise
Test:  uv run pytest tests/test_l04_prompt_management.py
Solution: solutions/course/04_prompt_management/exercise.py

UI tasks (do these after the code works):
  L04.U1  Prompts -> shopbot-system: diff v1 and v2.
  L04.U2  Open a generation from this run and check it links to its prompt version.
  L04.U3  KEY ONE: in the UI, move the "production" label to v2, then run
        `uv run python main.py`. The bot changes with no code change. Move it back.
  L04.U4  Stop Langfuse (docker compose stop langfuse-web) and run main.py. What happens?
        Why are generations made with a fallback prompt not linked to a version?
"""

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


def ensure_prompt(name: str, text: str, labels: list[str], config: dict, message: str) -> int:
    """Create a text prompt version. Return its version number."""
    # TODO[L04.1]  Create the prompt with langfuse.create_prompt(...): name, prompt text,
    #           type="text", labels, config, commit_message.
    # TODO[L04.2] (bonus) Re-running this file creates duplicate versions: create_prompt
    #           ALWAYS adds a new version, even for identical text. Skip it if the text is saved.
    #           Langfuse can't search by text, so check the versions one by one:
    #             1. latest = get_prompt(name, label="latest", cache_ttl_seconds=0).version
    #                (raises if the prompt doesn't exist yet → just create it)
    #             2. for n in range(latest, 0, -1):   # latest, ..., 2, 1
    #                  if get_prompt(name, version=n, cache_ttl_seconds=0).prompt == text:
    #                      return n                   # already saved, don't create
    #             3. no match → create_prompt as usual
    #           (cache_ttl_seconds=0: ask Langfuse fresh, not a cached copy)
    raise NotImplementedError


def main():
    print("1) Seeding prompts")
    # TODO[L04.3]  Create:
    #   - SYSTEM_PROMPT_NAME with SYSTEM_PROMPT_V1, label "production"
    #   - SYSTEM_PROMPT_NAME with SYSTEM_PROMPT_V2, label "staging"
    #   - JUDGE_PROMPT_NAME with JUDGE_PROMPT, label "production" (used in lesson 05)

    print("\n2) Fetching")
    # TODO[L04.4]  Fetch the prompts you just created and look inside.
    #   1. get_prompt(SYSTEM_PROMPT_NAME, ..., cache_ttl_seconds=0) three ways:
    #        label="production", label="staging", version=1  → print each .version
    #   2. On the staging one, print:
    #        .variables  the {{placeholders}} in its text
    #        .config     the settings saved with it (model, temperature)
    #        .compile(store_name="Acme Gadgets")  the text with {{store_name}} filled in
    #   Q: get_prompt caches for 60 s by default. Why turn that off here?

    # TODO[L04.5]  Now go to shopbot/agent.py (TODO L04.5 there) and make load_system_prompt
    #           fetch the prompt from Langfuse. The prompts exist now (L04.3), and
    #           L04.6 below needs the agent to use them.

    print("\n3) Same question, both versions")
    question = "What's your return policy for headphones?"
    for label in ["production", "staging"]:
        # TODO[L04.6]  Run the agent with prompt_label=label, tagged ["lesson-04", f"prompt-{label}"].
        #           Compare the answers and the tools used. Which version grounds its
        #           answer in the knowledge base?
        pass

    langfuse.flush()


if __name__ == "__main__":
    main()
