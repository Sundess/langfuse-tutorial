# Course map

Each lesson is a folder. Open its `LESSON.md`, read it, then do the TODOs it lists.
TODOs are tagged with their lesson, `TODO[L03.2]`, so you can find them with a search
for `TODO[L03`.

Each `LESSON.md` contains:

1. **Why it matters**: the problem this feature solves
2. **Concepts**: the mental model, with diagrams
3. **The code you need**: every API the exercise uses, shown on a different example
4. **Your task**: which files, which TODOs, how to run and test them
5. **Check it in the UI**: what you should see when it works
6. **Common mistakes**
7. **Self-check questions**, with answers hidden in a collapsible block

| # | Lesson | You edit | You run | Time |
|---|---|---|---|---|
| 00 | [Setup and the big picture](00_setup/LESSON.md) | `shopbot/config.py` | `python -m shopbot.config` | 30 min |
| 01 | [Traces and observations](01_traces/LESSON.md) | `01_traces/exercise.py` | `python -m course.01_traces.exercise` | 45 min |
| 02 | [Generations](02_generations/LESSON.md) | `02_generations/exercise.py`, `shopbot/llm.py` | `python -m course.02_generations.exercise` | 45 min |
| 03 | [Agent tracing and sessions](03_agent_tracing/LESSON.md) | `shopbot/tools.py`, `shopbot/agent.py`, `03_agent_tracing/exercise.py` | `python -m course.03_agent_tracing.exercise` | 1.5 h |
| 04 | [Prompt management](04_prompt_management/LESSON.md) | `04_prompt_management/exercise.py`, `shopbot/agent.py` | `python -m course.04_prompt_management.exercise` | 1 h |
| 05 | [Scores and LLM-as-a-judge](05_scores_and_judges/LESSON.md) | `shopbot/judge.py`, `05_scores_and_judges/exercise.py` | `python -m course.05_scores_and_judges.exercise` | 1 h |
| 06 | [Datasets and experiments](06_datasets_and_experiments/LESSON.md) | `dataset.py`, `experiment.py` | `python -m course.06_datasets_and_experiments.dataset` (then `.experiment`) | 1.5 h |
| 07 | [Evaluating production](07_production_evals/LESSON.md) | `07_production_evals/exercise.py` + UI tasks | `python -m course.07_production_evals.exercise` | 1.5 h |
| 08 | [**Capstone: HelpDesk Copilot**](08_capstone/LESSON.md) | your own project in `capstone/` | | 2–4 days |

Prefix every command with `uv run`. Test lesson N with `uv run pytest tests/test_lNN_*.py`.

Langfuse docs, if you want to go deeper: https://langfuse.com/docs
