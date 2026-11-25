# Learn Langfuse by building ShopBot

You build a Gemini customer-support agent ("ShopBot", for a fake store) and
instrument it with a self-hosted Langfuse, one exercise at a time. You'll cover
**agent tracing, prompt management, evals and experiments**.

```
lessons/     READ FIRST: one lesson per phase (concepts, code, tasks, self-check)
exercises/   YOUR work: skeletons with numbered TODOs and hints
solutions/   working answers. Same file names, same TODO numbers
shared/      given: fake store data, prompt texts, dataset test cases
docker/      self-hosted Langfuse
main.py      chat with the bot:  --mine = your agent,  default = solution agent
```

**Start with [lessons/](lessons/README.md).** Each lesson explains the concepts and the
APIs you need, then sends you to its exercise.

**How to work:**
1. Read the lesson. Then open the exercise file and read its docstring (goal, run command, "done when").
2. Do the TODOs in order. Each one has a hint naming the function to look up.
3. Run it, then check the result in the UI at http://localhost:3000.
4. Stuck? Look only at the same TODO number in the matching `solutions/` file.
5. Answer the questions in the docstring. The answers are at the bottom of the solution.

**Stuck on one file but want to keep going?** Exercises import each other
(`from exercises.agent import run_agent`). Change that one import to `solutions.`
and carry on, then come back to it later.

---

## Phase 0: Setup

```bash
cd docker && docker compose up -d     # if "permission denied": sudo, or add yourself to the docker group
docker compose logs -f langfuse-web   # wait for "Ready", then Ctrl+C
```
Log in at http://localhost:3000 with **admin@example.com / password123**. The project
and its API keys are created automatically, and `.env` already has the matching keys.

Put your Gemini key in `.env` (`GEMINI_API_KEY`, free at https://aistudio.google.com/apikey), then:
```bash
uv sync
```

| Exercise | File | Done when |
|---|---|---|
| 0 | `exercises/config.py` | `uv run python -m exercises.config` prints `Langfuse auth: True` |

## Phase 1: Tracing basics

| Exercise | File | You learn |
|---|---|---|
| 1 | `exercises/ex01_tracing.py` | `@observe`, observation types, generations with token usage, `with` spans, events, `propagate_attributes` (user/session/tags), `flush` |
| 1b | `exercises/llm.py` | a reusable traced LLM call: system prompt, chat history, params, errors |

## Phase 2: Agent tracing

| Exercise | File | You learn |
|---|---|---|
| 2a | `exercises/tools.py` | `tool` / `retriever` observation types, WARNING levels |
| 2b | `exercises/agent.py` (Part A) | tracing a tool-calling loop: agent → generation → tool → generation |
| 2 | `exercises/ex02_agent.py` | multi-turn **sessions**, the timeline view, filtering by level |

Then chat with your own agent: `uv run python main.py --mine`. Type `-` after a
bad answer, then find that trace by its score.

## Phase 3: Prompt management

| Exercise | File | You learn |
|---|---|---|
| 3 | `exercises/ex03_prompts.py` | creating versions, labels, variables, config, fetching by label or version, caching |
| 3.4 | `exercises/agent.py` (Part B) | the agent fetches its prompt from Langfuse, with a fallback, and links the version |

UI tasks are listed in the ex03 docstring. The most important one is **3.U3**: move
the `production` label to v2 in the UI and watch the bot change with no code change.

## Phase 4: Scores and evals

| Exercise | File | You learn |
|---|---|---|
| 4a | `exercises/judge.py` | LLM-as-a-judge with a managed judge prompt, traced as an `evaluator` |
| 4 | `exercises/ex04_scores.py` | NUMERIC / BOOLEAN / CATEGORICAL scores, inline vs by-trace-id, user feedback |

## Phase 5: Datasets and experiments

| Exercise | File | You learn |
|---|---|---|
| 5 | `exercises/ex05_dataset.py` | datasets, idempotent items, adding real traces to a dataset from the UI |
| 6 | `exercises/ex06_experiment.py` | `run_experiment`: task, item evaluators (rule-based, trajectory, LLM judge), run evaluators |

Run ex06 with `--label production` and with `--label staging`, then **Compare** the
runs in the UI. Done when you can say, with numbers, which prompt is better.

## Phase 6: Production evals

| Exercise | File | You learn |
|---|---|---|
| 7 | `exercises/ex07_batch_eval.py` | applying a new metric to existing traces with `run_batched_evaluation` |

UI-only tasks (no code, no solutions):
- **6.U1 LLM connection:** Settings → LLM Connections → add Google AI Studio with your Gemini key.
- **6.U2 Managed judge:** Evaluation → LLM-as-a-Judge → create an evaluator from a
  template (e.g. Hallucination). Target traces tagged `ex-02`, and map
  `{{input}}`/`{{output}}` to the trace input/output. Run ex02 again: new traces get
  scored automatically. How is this different from what you did in ex04?
- **6.U3 Annotation queue:** create a queue with a `helpfulness` 1-5 score config.
  Score 5 traces by hand. Do your scores agree with the LLM judge?
- **6.U4 Playground:** open a generation → Open in Playground → change the prompt →
  rerun → save as a new prompt version.
- **6.U5 Dashboard:** chart cost by model, p95 latency of `shopbot-agent`, and
  average `judge_correctness` by prompt version.

## Final challenge (no solution)
Write a v3 system prompt. Prove with an ex06 experiment that it beats v2 on every
metric, then promote it to `production` in the UI. Finally, add a dataset item that
v3 still gets wrong.

---

## Cheat sheet (Langfuse Python SDK v5)

| Concept | API |
|---|---|
| Client | `from langfuse import get_client` → `langfuse = get_client()` |
| Observation from a function | `@observe(name=..., as_type="span"\|"generation"\|"agent"\|"tool"\|"retriever"\|"evaluator")` |
| Observation from a block | `with langfuse.start_as_current_observation(as_type=..., name=...) as obs: obs.update(...)` |
| Update the current one | `langfuse.update_current_span(...)`, `langfuse.update_current_generation(...)` |
| Event | `langfuse.create_event(name=...)` |
| Trace attributes | `with propagate_attributes(user_id=, session_id=, tags=, metadata=, trace_name=):` |
| Trace id / URL | `langfuse.get_current_trace_id()`, `langfuse.get_trace_url(trace_id=)` |
| Scores | `score_current_trace`, `score_current_span`, `create_score(trace_id=...)` |
| Prompts | `create_prompt`, `get_prompt(name, label=/version=, fallback=)`, `.compile(**vars)`, `.config`, `.is_fallback` |
| Datasets | `create_dataset`, `create_dataset_item`, `get_dataset` |
| Experiments | `dataset.run_experiment(task=, evaluators=, run_evaluators=)`, `Evaluation(...)` |
| Batch evals | `langfuse.run_batched_evaluation(mapper=, evaluators=, filter=)` |
| Send before exit | `langfuse.flush()` |

Old tutorials use the v2/v3 API (`langfuse.trace()`, `update_current_trace()`).
Those calls don't exist in v5, so use this table instead.

## Troubleshooting
- **Nothing in the UI:** you're missing `flush()`, or keys/URL are wrong (run `exercises.config`).
- **"Returning fallback prompt" warning:** ex03 hasn't seeded prompts yet, or Langfuse is down.
- **Gemini 429:** free-tier rate limit. Use `--no-judge` in ex06 and lower concurrency.
- **Model not found:** change `GEMINI_MODEL` in `.env`, and the `model` in the prompt config.
- **No cost shown:** add a price for your model under Settings → Models.
- **ex07 finds 0 items:** check the filter in `main()` against the observation filters in the UI.
