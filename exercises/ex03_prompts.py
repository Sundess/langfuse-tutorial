"""EXERCISE 03 - Prompt management.

You'll learn: versions, labels, variables ({{store_name}}), config, linking a
prompt version to the generations it produced, and fallbacks.

Run:  uv run python -m exercises.ex03_prompts
Solution: solutions/ex03_prompts.py

UI tasks (do these after the code works):
  3.U1  Prompts -> shopbot-system: diff v1 and v2.
  3.U2  Open a generation from this run and check it links to its prompt version.
  3.U3  KEY ONE: in the UI, move the "production" label to v2, then run
        `uv run python main.py --mine`. The bot changes with no code change. Move it back.
  3.U4  Stop Langfuse (docker compose stop langfuse-web) and run main.py. What happens?
        Why are generations made with a fallback prompt not linked to a version?
"""

from langfuse import propagate_attributes

from exercises.agent import run_agent
from exercises.config import langfuse
from shared.prompt_texts import (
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
    # TODO 3.1  Create the prompt with langfuse.create_prompt(...): name, prompt text,
    #           type="text", labels, config, commit_message.
    # TODO 3.1b (bonus) Re-running this file creates duplicate versions. Make it skip
    #           creation when a version with the same text already exists.
    #           Hint: get_prompt(name, version=n, cache_ttl_seconds=0) for n = latest..1
    raise NotImplementedError


def main():
    print("1) Seeding prompts")
    # TODO 3.2  Create:
    #   - SYSTEM_PROMPT_NAME with SYSTEM_PROMPT_V1, label "production"
    #   - SYSTEM_PROMPT_NAME with SYSTEM_PROMPT_V2, label "staging"
    #   - JUDGE_PROMPT_NAME with JUDGE_PROMPT, label "production" (used in ex04)

    print("\n2) Fetching")
    # TODO 3.3  Fetch the system prompt three ways: label="production", label="staging",
    #           version=1. Print each one's .version, the staging prompt's .variables
    #           and .config, and staging compiled with store_name="Acme Gadgets".
    #           Why pass cache_ttl_seconds=0 here? What's the default caching?

    # TODO 3.4  Now go to exercises/agent.py and make load_system_prompt use Langfuse.

    print("\n3) Same question, both versions")
    question = "What's your return policy for headphones?"
    for label in ["production", "staging"]:
        # TODO 3.5  Run the agent with prompt_label=label, tagged ["ex-03", f"prompt-{label}"].
        #           Compare the answers and the tools used. Which version grounds its
        #           answer in the knowledge base?
        pass

    langfuse.flush()


if __name__ == "__main__":
    main()
