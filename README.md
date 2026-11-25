# Learn Langfuse by building ShopBot

A hands-on course. You build **ShopBot**, a Gemini customer-support agent for a fake
store, and instrument it with a self-hosted **Langfuse**, one lesson at a time:
**agent tracing → prompt management → evals → experiments → production monitoring**.
It finishes with a capstone you build from scratch.

## Project structure

```
langfuse_proj/
├── README.md                     ← you are here: setup, structure, workflow
├── .env.example                  copy to .env: Gemini key + Langfuse keys
├── main.py                       chat with ShopBot in the terminal (every turn traced)
│
├── course/                       THE COURSE: one folder per lesson
│   ├── README.md                 course map: lessons, files, commands, time
│   ├── 00_setup/LESSON.md
│   ├── 01_traces/
│   │   ├── LESSON.md             read first: concepts, code you need, tasks, self-check
│   │   └── exercise.py           the script for this lesson (TODO[L01.x])
│   ├── 02_generations/           LESSON.md, exercise.py
│   ├── 03_agent_tracing/         LESSON.md, exercise.py
│   ├── 04_prompt_management/     LESSON.md, exercise.py
│   ├── 05_scores_and_judges/     LESSON.md, exercise.py
│   ├── 06_datasets_and_experiments/  LESSON.md, dataset.py, experiment.py
│   ├── 07_production_evals/      LESSON.md, exercise.py (+ UI tasks)
│   └── 08_capstone/LESSON.md     the final project brief
│
├── shopbot/                      THE APP YOU BUILD UP across lessons
│   ├── config.py                 L00: Langfuse + Gemini clients
│   ├── llm.py                    L02: traced Gemini call (a "generation")
│   ├── tools.py                  L03: traced tools
│   ├── agent.py                  L03 + L04: the agent loop, then managed prompts
│   ├── judge.py                  L05: LLM-as-a-judge
│   └── content/                  given, no TODOs: store data, prompt texts, test cases
│
├── solutions/                    answers, mirroring the layout above
│   ├── shopbot/                  solved app modules
│   └── course/NN_*/              solved lesson scripts
│
├── tests/                        automatic checks per lesson (no API key or server needed)
│   ├── conftest.py               fake Gemini + in-memory span capture
│   └── test_l00_setup.py … test_l07_production_evals.py
│
├── capstone/
│   └── data/                     handbook, employees, answer keys for the capstone
│                                 (your capstone code goes in capstone/)
└── docker/                       self-hosted Langfuse (docker compose; copy .env.example to .env)
```

**Two kinds of files you edit:**
- **`shopbot/*.py`** is the app. It grows lesson by lesson, and later lessons import it.
- **`course/NN_*/*.py`** are the lesson scripts. Each one uses the app to practise one Langfuse feature.

Every TODO is tagged with its lesson and step, like **`TODO[L03.2]`**. To see everything
for a lesson, search the project for `TODO[L03`.

## How to work through a lesson

```
1. Read     course/NN_*/LESSON.md
2. Code     the TODOs it lists (in shopbot/ and/or course/NN_*/)
3. Test     uv run pytest tests/test_lNN_*.py        ← instant feedback, offline
4. Run      uv run python -m course.NN_name.exercise ← real Gemini + real Langfuse
5. Look     at the result in the Langfuse UI (each lesson says what to check)
6. Reflect  answer the self-check questions at the end of the lesson
```

**Stuck?**
- **Read only the matching step** in `solutions/`: the same file path, and the same `L03.2` comment.
- **Keep going with a solved module.** Load the solution version of any app module without
  touching your files:
  ```bash
  SHOPBOT_IMPL=solutions:tools uv run pytest tests/test_l03_agent_tracing.py   # just tools
  SHOPBOT_IMPL=solutions:tools,agent uv run python main.py                     # several
  SHOPBOT_IMPL=solutions uv run python main.py                                 # whole app
  ```
- **Run a solved lesson script:** `uv run python -m solutions.course.03_agent_tracing.exercise`

| Lesson | Topic | Test file |
|---|---|---|
| [00](course/00_setup/LESSON.md) | Setup and the big picture | `test_l00_setup.py` |
| [01](course/01_traces/LESSON.md) | Traces and observations | `test_l01_traces.py` |
| [02](course/02_generations/LESSON.md) | Generations (LLM calls) | `test_l02_generations.py` |
| [03](course/03_agent_tracing/LESSON.md) | Agent tracing and sessions | `test_l03_agent_tracing.py` |
| [04](course/04_prompt_management/LESSON.md) | Prompt management | `test_l04_prompt_management.py` |
| [05](course/05_scores_and_judges/LESSON.md) | Scores and LLM-as-a-judge | `test_l05_scores_and_judges.py` |
| [06](course/06_datasets_and_experiments/LESSON.md) | Datasets and experiments | `test_l06_datasets_and_experiments.py` |
| [07](course/07_production_evals/LESSON.md) | Evaluating production | `test_l07_production_evals.py` |
| [08](course/08_capstone/LESSON.md) | **Capstone: HelpDesk Copilot** | you write your own |

More detail per lesson (files, commands, time) is in the [course map](course/README.md).

---

## Setup (once)

**1. Create the env files** (both are git-ignored, so a fresh clone doesn't have them)
```bash
cp .env.example .env                  # app config: Gemini key + Langfuse keys
cp docker/.env.example docker/.env    # Langfuse server: auto-creates the project, keys, login
```

**2. Start Langfuse**
```bash
cd docker
docker compose up -d                  # first start pulls ~2-3 GB
docker compose logs -f langfuse-web   # wait for "Ready", then Ctrl+C
```
If you get `permission denied ... docker.sock`, use `sudo`, or add yourself to the docker
group once: `sudo usermod -aG docker $USER`, then log out and in.

Open http://localhost:3000 and log in with **admin@example.com / password123**. The
project and its API keys are created automatically from `docker/.env`, and `.env`
already contains the matching keys. Ports used: 3000, 5432, 6379, 8123, 9000, 9090.

**3. Configure and install**
```bash
# put your Gemini key in .env:  GEMINI_API_KEY=...   (free: https://aistudio.google.com/apikey)
uv sync
```

**4. Check the toolchain:** `SHOPBOT_IMPL=solutions uv run pytest` should show all tests passing.
Then run `uv run pytest`: everything fails, and that's your to-do list. Start with
[lesson 00](course/00_setup/LESSON.md).

## Chat with your bot

```bash
uv run python main.py                    # your shopbot/ code
uv run python main.py --label staging    # another prompt label (lesson 04)
```
Type `+` or `-` after an answer to send feedback (a score), and `quit` to exit.

## About the tests

The tests replace Gemini with a scripted fake and capture Langfuse spans in memory, so
they check *how you traced* things, as well as the result: observation names, types,
nesting, levels, user/session ids, token usage, prompt links, and score names and types.
They run in about a second and need no API key or server.

What they can't check is the Langfuse UI, so each lesson's "Check it in the UI" section
still matters.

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

Old tutorials use the v2/v3 API (`langfuse.trace()`, `update_current_trace()`). Those
calls don't exist in v5, so use this table instead.

## Troubleshooting
- **Nothing in the UI:** you're missing `flush()`, or the keys/URL are wrong. Run `uv run python -m shopbot.config`.
- **"Returning fallback prompt" warning:** lesson 04 hasn't seeded the prompts yet, or Langfuse is down.
- **Gemini 429:** free-tier rate limit. Use `--no-judge` in lesson 06's experiment and keep concurrency low.
- **Model not found:** change `GEMINI_MODEL` in `.env`, and the `model` in the prompt config.
- **No cost shown:** add a price for your model under Settings → Models.
- **Lesson 07 finds 0 items:** check the filter in `main()` against the observation filters in the UI.
- **A test fails with "shopbot/config.py is not finished yet":** do lesson 00 first. Every other lesson depends on it.
