# Lesson 00: Setup and the big picture

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | `.env` (copy of `.env.example`) | **edit:** set `GEMINI_API_KEY` |
> | `docker/.env` (copy of `docker/.env.example`) | copy only, no edits |
> | **`shopbot/config.py`** | **edit:** TODOs `L00.1`–`L00.4` |
> | `tests/test_l00_setup.py` | run it, don't edit |
> | `solutions/shopbot/config.py` | the answer: look only if you're stuck |

## Why it matters

A normal program is deterministic: the same input gives the same output, and a
stack trace tells you what went wrong. An LLM app is different:

- The same input can give different outputs.
- It can be "wrong" without crashing: it answers confidently with an invented refund policy.
- An agent makes a chain of decisions (which tool, which arguments, when to stop),
  and any step can go off the rails.
- Quality depends on text (prompts) that changes often, and every change can
  silently break something that used to work.
- Every call costs money and time.

So you need to **see** what happened inside each request (tracing), **change
prompts safely** (prompt management), and **measure quality** instead of eyeballing
it (evals and experiments). Langfuse is an open-source platform that does all of these.

## Concepts

### What Langfuse gives you

| Feature | Question it answers |
|---|---|
| **Tracing** | What exactly happened in this request? Which prompt, which tool calls, how long, how much did it cost? |
| **Sessions / users** | What did this user's whole conversation look like? |
| **Prompt management** | Which prompt version is live? Can I change it without a deploy? Can I roll back? |
| **Scores** | How good was this answer, according to a user, a rule, an LLM judge, or a human reviewer? |
| **Datasets** | What test cases do I care about? |
| **Experiments** | Is version B better than version A on those test cases? |
| **Online evaluators / annotation queues** | How good is live traffic, continuously? |
| **Dashboards** | Cost, latency and quality trends over time. |

### The improvement loop

This is how the features fit together. You'll build every arrow in this course.

```
            ┌──────────────┐
            │  Production  │  traces + scores (lessons 01-03, 05)
            └──────┬───────┘
                   │ find bad answers
                   ▼
            ┌──────────────┐
            │   Dataset    │  turn failures into test cases (lesson 06)
            └──────┬───────┘
                   │ try a fix (new prompt version, lesson 04)
                   ▼
            ┌──────────────┐
            │  Experiment  │  is the fix better? (lesson 06)
            └──────┬───────┘
                   │ yes → move the "production" label
                   ▼
            ┌──────────────┐
            │   Monitor    │  online evals on live traffic (lesson 07)
            └──────┬───────┘
                   └──────► back to Production
```

### How self-hosted Langfuse is built

`docker compose up` starts these containers:

```
 your app (Python SDK)                    you (browser)
        │  HTTPS: spans (OpenTelemetry),         │
        │  prompts, scores, datasets             │
        ▼                                        ▼
  ┌────────────────────────── langfuse-web :3000 ─────────────────────┐
  │                       UI + public API                             │
  └───────┬──────────────────┬───────────────────┬────────────────────┘
          │                  │                   │
     Postgres            Redis (queue)       MinIO (S3)
  users, projects,           │              raw event payloads
  prompts, datasets,         ▼
  score configs       langfuse-worker ──────► ClickHouse
                      (async processing)      traces, observations, scores
                                              (fast analytics)
```

You don't need to operate any of this. What matters: ingestion is **asynchronous**.
A trace may take a few seconds to appear in the UI after your script sends it.

### How the SDK works

The Python SDK (v5) is built on **OpenTelemetry (OTel)**, the industry standard for
tracing. In practice:

- `get_client()` returns one shared client per process, configured from env vars.
- When your code creates an observation, the SDK does **not** send it straight away.
  It buffers spans and a background thread exports them in batches.
- So a short script must call `langfuse.flush()` before it exits, or the last
  batch is lost. A long-running web server doesn't need to.
- Because it's OTel, other OTel instrumentation (e.g. auto-instrumented HTTP
  clients or LLM SDKs) can send spans into the same traces.

### Authentication

A Langfuse **project** has an API key pair:

| Env var | What it is |
|---|---|
| `LANGFUSE_PUBLIC_KEY` | `pk-lf-...`, identifies the project |
| `LANGFUSE_SECRET_KEY` | `sk-lf-...`, authenticates. Keep it secret. |
| `LANGFUSE_BASE_URL` | where Langfuse runs: `http://localhost:3000` for us |

Our `docker/.env` creates the org, project, keys and a login user on first start
(the "headless init" feature), so you can skip the signup screens.

## The code you need

```python
import os
from dotenv import load_dotenv

load_dotenv()  # 1. put .env values into os.environ

from langfuse import get_client  # 2. reads LANGFUSE_* from os.environ
from google import genai  #    reads GEMINI_API_KEY from os.environ

langfuse = get_client()
gemini = genai.Client()

print(langfuse.auth_check())  # True if keys + URL are correct
```

**Order matters:** if you create the clients *before* `load_dotenv()`, they see an
empty environment. Langfuse then warns about missing keys, and Gemini can't find its key.

## Your task

1. Do steps 1–3 of [Getting started](../../README.md#getting-started) in the main README:
   create the env files, start Langfuse and log in, then run `uv sync`.
2. **Edit `.env`:** set `GEMINI_API_KEY=` to your key. Leave the `LANGFUSE_*` lines as they are.
3. **Edit `shopbot/config.py`.** It has four TODOs:

   | TODO | What to write |
   |---|---|
   | `L00.1` | load the `.env` file, **before** the clients are created |
   | `L00.2` | replace `langfuse = None` with the Langfuse client |
   | `L00.3` | replace `gemini = None` with the Gemini client |
   | `L00.4` | at the bottom, print the result of the Langfuse auth check |

   Leave `MODEL = ...` as it is. Every other lesson imports `langfuse`, `gemini` and
   `MODEL` from this file, so keep those three names.
4. **Test** (offline, instant): `uv run pytest tests/test_l00_setup.py`. All 3 should pass.
5. **Run** against the real server: `uv run python -m shopbot.config`. It should
   print `Langfuse auth: True`.

## Check it in the UI

- Log in at http://localhost:3000 and open the **ShopBot** project.
- Settings → API Keys: the `pk-lf-local-learning` key is there.
- Click around the left sidebar: Tracing, Prompts, Datasets, Scores, Evaluation,
  Dashboards. Everything is empty for now.

## Common mistakes

| Symptom | Cause |
|---|---|
| `auth_check()` returns False or raises | Langfuse isn't up yet, or the keys/URL are wrong |
| "Authentication error" warnings later | `load_dotenv()` ran after `get_client()` |
| Port 3000 already in use | another dev server is running; stop it |
| Images fail to pull | no internet, or the Docker daemon isn't running |

## Self-check

1. Why can't you test an LLM app the way you test a normal function?
2. Why must a short script call `flush()`?
3. Which secret must never be committed to git?

<details><summary>Answers</summary>

1. Outputs are non-deterministic and can be wrong without erroring, so you need
   graded evaluation (scores) over many cases, not exact `assert ==` checks.
2. Spans are batched and exported by a background thread. If the process exits
   before the next export, the buffered spans are lost.
3. `LANGFUSE_SECRET_KEY` (and your `GEMINI_API_KEY`). That's why `.env` is in `.gitignore`.
</details>
