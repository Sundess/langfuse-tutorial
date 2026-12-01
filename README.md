# Learn Langfuse by building ShopBot

A hands-on course. You build **ShopBot**, a Gemini customer-support agent for a fake
store, and instrument it with a self-hosted **Langfuse**, one lesson at a time:
**agent tracing → prompt management → evals → experiments → production monitoring**.
It finishes with a capstone you build from scratch.

## Getting started

### Prerequisites

| You need | Check with | Get it |
|---|---|---|
| **Docker** with Compose v2 | `docker compose version` | https://docs.docker.com/get-docker/ |
| **uv** (Python package manager) | `uv --version` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **Python 3.12+** | `uv python list` | uv installs it for you if it's missing |
| **A Gemini API key** | | free at https://aistudio.google.com/apikey |
| ~4 GB free disk; free ports 3000, 3030, 3031, 5432, 6379, 8123, 9000, 9090, 9091 | | stop other dev servers on those ports |

### Step 1: Get the project and create the env files

```bash
cd langfuse_proj                      # the project folder (clone it first if needed)
cp .env.example .env                  # app config: Gemini key + Langfuse keys
cp docker/.env.example docker/.env    # Langfuse server: auto-creates project, keys, login
```

Open `.env` and set your Gemini key:

```bash
GEMINI_API_KEY=your-key-here
```

That's the only line you have to change. The rest can stay as they are:

| Variable | Default | Change it? |
|---|---|---|
| `GEMINI_API_KEY` | `your-gemini-api-key` | **Yes.** Paste your key from https://aistudio.google.com/apikey |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Only if your key can't use this model |
| `LANGFUSE_PUBLIC_KEY` | `pk-lf-local-learning` | No. It matches the key `docker/.env` creates when Langfuse first starts |
| `LANGFUSE_SECRET_KEY` | `sk-lf-local-learning` | No, same reason |
| `LANGFUSE_BASE_URL` | `http://localhost:3000` | No, as long as you run Langfuse locally with Docker |
| `LANGFUSE_TRACING_ENVIRONMENT` | `development` | Optional. It's a label you can filter by in the Langfuse UI |

You don't need to edit `docker/.env` either. Its defaults are fine for local learning. If you
do change `LANGFUSE_INIT_PROJECT_PUBLIC_KEY` or `LANGFUSE_INIT_PROJECT_SECRET_KEY` there, set
`LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` in `.env` to the same values. Those keys are
only created the first time Langfuse starts, so changing them later also means resetting the
Docker volumes (`docker compose down -v`).

### Step 2: Start Langfuse

```bash
cd docker
docker compose up -d                  # first start pulls ~2-3 GB of images
docker compose logs -f langfuse-web   # wait until you see "Ready", then press Ctrl+C
cd ..
```

If you get `permission denied ... docker.sock`, either prefix the commands with `sudo`, or
add yourself to the docker group once (`sudo usermod -aG docker $USER`, then log out and
back in).

✅ **Check:** open http://localhost:3000 and log in with **admin@example.com /
password123**. You should see a project called **ShopBot**.
(Curious why there are 7 containers? See [docker/README.md](docker/README.md).)

### Step 3: Install the Python dependencies

```bash
uv sync
```

### Step 4: Check that the toolchain works

```bash
SHOPBOT_IMPL=solutions uv run pytest -q
```

✅ **Check:** `59 passed`. This runs the test suite against the *solutions*, which proves
Python, the dependencies and the test harness all work. It doesn't need Docker or your
Gemini key.

Now run it against **your** (still empty) code:

```bash
uv run pytest -q
```

✅ **Expected:** everything fails or errors with *"shopbot/config.py is not finished yet: do
lesson 00 first"*. That's your to-do list: by the end of the course, all of it passes.

### Step 5: Do lesson 00 (about 30 minutes)

1. Read [course/00_setup/LESSON.md](course/00_setup/LESSON.md): what Langfuse is, and how the pieces fit.
2. Open `shopbot/config.py` and do the four `TODO[L00.x]` steps.
3. Test it:
   ```bash
   uv run pytest tests/test_l00_setup.py
   ```
4. Run it against the real Langfuse:
   ```bash
   uv run python -m shopbot.config
   ```
   ✅ **Check:** it prints `Langfuse auth: True`.

### Step 6: Keep going

Move on to [lesson 01](course/01_traces/LESSON.md), and follow the loop in
[How to work through a lesson](#how-to-work-through-a-lesson) for every lesson after it.
Each lesson takes 45 minutes to 1.5 hours. The capstone takes 2–4 days.

**If you get stuck in the first steps:**

| Problem | Fix |
|---|---|
| `docker compose` not found | install Docker Desktop / the Compose v2 plugin |
| Port already in use | stop whatever runs on that port (`sudo lsof -i :3000`), then `docker compose up -d` again |
| UI not up after a few minutes | `docker compose ps`: every service should be `running`/`healthy`. Check `docker compose logs langfuse-web` |
| `Langfuse auth: False` | Langfuse isn't ready yet, or `.env` keys don't match `docker/.env`. Re-copy both example files |
| Want to start completely fresh | `cd docker && docker compose down -v && docker compose up -d` (deletes all Langfuse data) |

---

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
├── scripts/sync-course.sh         bring course fixes from main into your branch (see Branches)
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

## Branches: doing the course vs fixing the course

There are two branches, so your answers and the course itself never get mixed up:

| Branch | What lives there | Who changes it |
|---|---|---|
| **`main`** | the course: lessons, skeletons with TODOs, tests, solutions, data, docker | **only course fixes**, never your answers |
| **`my-course`** | your work: the TODOs you've filled in, your capstone | you, every lesson |

**Day to day,** stay on `my-course` and commit as you go:
```bash
git switch my-course
git add -A && git commit -m "lesson 03: agent tracing done"
```

### When the course itself has a problem

Sometimes it isn't your code that's wrong but the course: a mistake in a lesson, a test
that's wrong, a solution that doesn't work with a newer SDK, a confusing TODO hint. Fix
it **on `main`**, then pull the fix into your branch:

```bash
# 1. save your own work
git add -A && git commit -m "wip: lesson 04"

# 2. fix the course on main
git switch main
#    ... edit the LESSON.md / test / solution / skeleton hint ...
SHOPBOT_IMPL=solutions uv run pytest -q              # the course must still pass
uv run ruff check . && uv run ruff format --check .  # and still lint clean
git add -A && git commit -m "Fix lesson 04: <what was wrong>"

# 3. back to your work, with the fix
git switch my-course
scripts/sync-course.sh                               # merges main into my-course + re-runs checks
```

**What counts as "the course" (fix on `main`) vs "your work" (on `my-course`):**

| Fix on `main` | Keep on `my-course` |
|---|---|
| `course/*/LESSON.md`, `README.md`, `docker/` | your filled-in TODOs in `shopbot/*.py` |
| `tests/`, `solutions/` | your filled-in TODOs in `course/*/*.py` |
| `shopbot/content/` (given data) | your capstone code in `capstone/` |
| the *skeletons*: TODO text and hints, never answers | notes, experiments, scratch files |

**If the sync reports a conflict:** a course fix touched a skeleton file you've already
filled in. Open the files git lists, keep **your** implementation, apply the fix by
hand, then run `git add <files> && git commit --no-edit`.

**Prefer not to switch branches?** Check out `main` in a second folder once, and make
course fixes there while your work stays open:
```bash
git worktree add ../langfuse_proj-main main   # a second folder that is always on main
cd ../langfuse_proj-main && uv sync           # it gets its own .venv
#    ... fix, test, commit there ...
cd -  && scripts/sync-course.sh               # back in your folder: pull the fix in
```

## Lint and format

The project uses [Ruff](https://docs.astral.sh/ruff/), configured in `pyproject.toml`.
Run it before you commit:

```bash
uv run ruff check .        # lint (add --fix for the safe auto-fixes)
uv run ruff format .       # format, including Python code blocks in the .md lessons
```

The exercise skeletons (`course/**/*.py` and the `shopbot/` files you edit) are exempt from
the unused-import and unused-variable rules (F401, F841, B007). Those imports get used once
you finish the TODOs, so `--fix` must not delete them.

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
