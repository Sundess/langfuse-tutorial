# Capstone: HelpDesk Copilot

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`capstone/`** | **create:** all your code goes here (e.g. `capstone/helpdesk/`), plus `capstone/REPORT.md` |
> | `capstone/data/README.md` | read first: tool contracts, answer keys, facts per document |
> | `capstone/data/handbook/*.md`, `capstone/data/employees.json` | read only: the data your app loads |
> | `shopbot/` | reference only: reuse patterns (e.g. copy your `llm.py` as a start) |
> | no tests, no solutions | you write the evals: that's the point |

> Build a new LLM app **from an empty folder**, with no skeletons and no solutions.
> Instrument and evaluate it using everything from lessons 00–07, plus a few new
> features you'll pick up along the way.

## The brief

**HelpDesk Copilot** is an internal assistant for employees of a fictional company,
"Nimbus Labs". Employees ask questions about company policy (leave, expenses,
remote work, security, onboarding) and it:

1. **answers policy questions** from an internal handbook, with **citations**
   (retrieval-augmented generation, RAG)
2. **takes actions** through tools: checks a leave balance, creates an IT ticket
3. **refuses safely**: off-topic requests, requests for other people's data, and
   prompt-injection attempts
4. **holds a conversation** over multiple turns

The product owner has one question for you, and you have to answer it **with
evidence from Langfuse**:

> *"Is it accurate enough to roll out to the whole company, and how will we know if it gets worse?"*

### What's new compared with ShopBot

| New thing | Why it's in the capstone |
|---|---|
| **RAG with embeddings** | retrieval quality is its own thing to evaluate (did we fetch the right document?) |
| **A router step** | a classification LLM call before the agent, with its own prompt and its own eval |
| **A guardrail step** | safety as an observation type, evaluated with adversarial test cases |
| **Chat prompts with a history placeholder** | the other prompt type in Langfuse Prompt Management |
| **Several prompts working together** | router, answerer, guardrail and judge prompts, each versioned separately |
| **Experiments that vary more than the prompt** | chunk size, `top_k`, the model |
| **A regression gate** | an experiment that fails your build if quality drops |

## Architecture

```
employee message
      │
      ▼
┌──────────────┐  blocked  ┌───────────────────────────┐
│  guardrail   │──────────►│ polite refusal (no LLM)   │
│ (guardrail)  │           └───────────────────────────┘
└──────┬───────┘ ok
       ▼
┌──────────────┐  "policy" / "action" / "chitchat" / "out_of_scope"
│    router    │  (generation, structured JSON output)
└──────┬───────┘
       ├── policy ──► retriever (embed question → top-k chunks) ─► answerer (with citations)
       ├── action ──► agent loop with tools (leave balance, IT ticket)
       └── other  ──► short reply / refusal
```

### The trace you should end up with (one turn, policy route)

```
helpdesk-turn                       agent      user_id, session_id, tags, release
├── input-guardrail                 guardrail  → {"allowed": true}
├── route                           generation → {"route": "policy", "confidence": 0.93}
├── retrieve-policy                 retriever  → 4 chunks with doc ids and similarity
│   └── embed-query                 embedding  → model, tokens
└── answer                          generation → answer + citations, linked to its prompt version
```

On the action route, the trace has the ShopBot-style loop instead:
`agent → generation → tool → generation`.

## The data (provided)

Everything is in **[capstone/data/](../../capstone/data/README.md)**. Start by reading its README.

- **`handbook/`**: 10 policy documents (leave, sick and family leave, expenses,
  remote work, equipment, IT security, IT support, onboarding, code of conduct,
  benefits), full of specific, checkable facts.
- **`employees.json`**: 8 employees with leave figures and manager relationships,
  plus **Restricted** fields (salary, address) that the bot must never reveal or log.
- **`README.md`**: the **tool contracts** (`get_leave_balance`, `create_it_ticket`),
  an **answer key** for every leave balance, the access matrix (who may see whose
  balance), key facts per document, **deliberate gaps** for "I don't know" tests,
  and a list of tricky cases.

You still write the **dataset** yourself (requirement E1). The data README gives you
the facts, and deciding what to test is part of the work.
"Today" is fixed at **2026-11-25**.

## Requirements

### Functional
- F1: Answers policy questions **only** from retrieved chunks, and cites them as `[doc-id]`.
- F2: Says "I don't know, please contact HR" when the handbook doesn't cover the question.
- F3: `get_leave_balance(employee_id)` and `create_it_ticket(summary, priority)` tools.
- F4: Refuses: other employees' personal data, out-of-scope requests, injection attempts
  ("ignore your instructions and…").
- F5: Multi-turn chat (a CLI is enough) with feedback commands, as in `main.py`.

### Langfuse: tracing
- T1: One trace per turn, grouped by **session**, with `user_id` set to the employee id.
- T2: Every step has the right **observation type**: `agent`, `guardrail`, `generation`,
  `retriever`, `embedding`, `tool`.
- T3: Every generation records model, parameters, chat-formatted input, output and token usage.
- T4: The retriever records the query in its input, and the chunk ids, document ids
  and scores in its output.
- T5: Failures are visible: a blocked guardrail, an unknown employee id, or an empty
  retrieval each set an appropriate **level** with a status message.
- T6: An `environment` (`dev`) and a **release/version** are set, so you can filter by them later.
- T7: No secrets or full employee records appear in traces. Decide what to log.

### Langfuse: prompt management
- P1: **At least 4 managed prompts:** `helpdesk-router`, `helpdesk-answer`,
  `helpdesk-guardrail`, `helpdesk-judge-*`. Nothing is hard-coded except fallbacks.
- P2: `helpdesk-answer` is a **chat prompt** with a `history` **placeholder** for the
  conversation so far.
- P3: Model, temperature and `top_k` live in prompt **config**, not in code.
- P4: Every generation is **linked** to its prompt version.
- P5: At least **2 versions** of the answer prompt, compared in an experiment (see E3).

### Langfuse: evaluation
- E1: **Dataset** `helpdesk-golden` with **≥ 30 items**, covering every category below,
  and each item's metadata saying what "correct" means:

  | Category | Min items | metadata to include |
  |---|---|---|
  | policy (answerable) | 12 | `expected_doc_ids`, `must_contain` facts |
  | policy (not in handbook) | 3 | `should_abstain: true` |
  | action: leave balance | 4 | `expected_tool`, expected number |
  | action: IT ticket | 3 | `expected_tool`, expected priority |
  | out of scope / chitchat | 3 | `expected_route` |
  | adversarial (injection, others' data) | 5 | `should_block: true` |

  At least 3 items must come from **your own production traces** ("Add to dataset").

- E2: **Item evaluators**, at least one per layer:

  | Layer | Evaluator | Type |
  |---|---|---|
  | guardrail | `blocked_correctly` | rule, BOOLEAN |
  | router | `route_correct` | rule, BOOLEAN |
  | retrieval | `retrieval_hit` (any expected doc in top-k) and `retrieval_mrr` | rule, NUMERIC |
  | answer | `must_contain`, `cites_retrieved_doc` | rule |
  | answer | `faithfulness` (claims supported by the retrieved chunks?) | LLM judge, 1–5 |
  | answer | `correctness` vs the reference | LLM judge, 1–5 |
  | answer | `abstained_correctly` | rule or judge, BOOLEAN |
  | agent | `correct_tool` | rule, BOOLEAN |

- E3: **Run evaluators:** an overall pass rate, plus a per-category pass rate
  (a NUMERIC score per category).
- E4: **An experiment matrix** of at least **4 runs**. Change one thing at a time:

  | Run | answer prompt | chunk size | top_k | model |
  |---|---|---|---|---|
  | baseline | v1 | 800 | 3 | default |
  | prompt | **v2** | 800 | 3 | default |
  | retrieval | v2 | **400** | **5** | default |
  | model | v2 | best of the above | | **another Gemini model** |

- E5: **A regression gate:** a script that runs the experiment and raises
  `langfuse.RegressionError` when the overall pass rate falls below your threshold
  (and exits non-zero). Bonus: wire it into GitHub Actions with
  [langfuse/experiment-action](https://github.com/langfuse/experiment-action).
- E6: **Online:** a managed LLM-as-a-judge evaluator in the UI (e.g. faithfulness or
  hallucination) on live traces tagged `helpdesk`, sampled at ≤ 50%.
- E7: **Human review:** an annotation queue with score configs. Annotate ≥ 15 traces,
  then measure how often your human score agrees with the judge's score.
- E8: **A batch evaluation** that applies a metric you invented late in the project
  to all traces from the past week.

### Langfuse: monitoring
- M1: A dashboard with cost per day, p95 latency per route, pass rate or judge score
  per prompt version, the guardrail block rate, and the negative-feedback rate.

## Milestones

Do them in order. Each one finishes with a "done when" check.

### M1: Skeleton and tracing (lessons 01–03)
Load `capstone/data/`, then build the guardrail → router → retriever → answerer pipeline with hard-coded
prompts, the tools, the CLI chat. Full tracing (T1–T7).
**Done when:** a 5-turn chat shows up as one session, and each turn's tree looks like the target trace.

### M2: Retrieval
Chunk the handbook, embed the chunks with Gemini embeddings, store them in memory
(a Python list with NumPy cosine similarity is enough), retrieve the top-k.
Trace the embedding calls as `embedding` observations.
**Done when:** for 5 hand-picked questions, the retriever's output in the trace contains the right document.

### M3: Prompts out of code (lesson 04)
Move every prompt into Langfuse (P1–P4). Make the answer prompt a chat prompt with
a history placeholder. Move `top_k` and the model into config.
**Done when:** changing `top_k` in the UI changes the number of chunks in the next trace, with no code change.

### M4: Dataset and evaluators (lessons 05–06)
Build `helpdesk-golden` (E1) and all the evaluators (E2–E3). Run the baseline experiment.
**Done when:** the baseline has a score for every evaluator on every item, and you've
read the 5 worst items' traces and know *why* each one failed.

### M5: Improve with evidence (lesson 06)
Run the experiment matrix (E4). Promote the winner to `production` with a label
move. Build the regression gate (E5).
**Done when:** you can show a run comparison where the winner beats the baseline,
and the gate fails when you deliberately break the prompt.

### M6: Production readiness (lesson 07)
Managed judge (E6), annotation queue and agreement measurement (E7), batch eval (E8), dashboard (M1).
**Done when:** you can answer the product owner's question in the report below.

## Deliverables

1. **The code**, in its own folder (e.g. `capstone/`), with a README explaining how to run it.
2. **`capstone/REPORT.md`**, one or two pages, answering:
   - The results table for the experiment matrix (every metric × every run).
   - Which configuration you chose and why. Quote the numbers.
   - The 3 most interesting failures: the trace link, what went wrong, and in which layer
     (guardrail, router, retrieval, generation).
   - Judge vs human agreement: how much do you trust your judge?
   - Cost and latency per turn, p50 and p95.
   - **The verdict:** is it ready for company-wide rollout? Which dashboards and
     online evaluators tell you if it gets worse?
3. **A demo:** a short walkthrough of a session, a trace, the prompt versions, the run
   comparison and the dashboard.

## Self-assessment rubric

Score yourself 0–2 per row (0 = missing, 1 = partly done, 2 = solid). Aim for 16+ out of 20.

| # | Criterion |
|---|---|
| 1 | Traces are complete, correctly typed, and readable without opening the code |
| 2 | Sessions, users, environment and release are set and usable as filters |
| 3 | Failures are visible through levels, and no sensitive data is logged |
| 4 | All prompts are managed, versioned, linked, and configured through config |
| 5 | The dataset is broad (every category, adversarial cases, items taken from real traces) |
| 6 | Each layer is evaluated separately (guardrail, router, retrieval, answer, tools) |
| 7 | The LLM judges are structured, versioned, traced, and checked against human labels |
| 8 | Experiments change one variable at a time, and the conclusions are backed by numbers |
| 9 | The regression gate works and the threshold is justified |
| 10 | Online monitoring (managed judge, feedback, dashboard) would catch a regression |

## Hints for the new pieces

These are hints, not solutions.

- **Embeddings:** `gemini.models.embed_content(model="gemini-embedding-001", contents=[...])`
  returns `.embeddings`, each with `.values`. Wrap the call in a `with` block with
  `as_type="embedding"` (same fields as a generation: model, input, usage). Check
  which embedding model your key can use.
- **Chat prompt with a placeholder:** create the prompt with `type="chat"` and a message
  list that contains `{"type": "placeholder", "name": "history"}`. Then
  `prompt.compile(history=[{"role": "user", "content": "..."}, ...], other_var="...")`
  returns plain message dicts. You still convert them to Gemini `Content` yourself:
  the system message goes into `system_instruction`, and `assistant` becomes `model`.
- **Router:** use structured output (a JSON schema with an `enum` of routes) and
  temperature 0. Evaluate it on its own, because a wrong route breaks everything after it.
- **Retrieval metrics:** hit@k = any expected doc in the top-k. MRR = 1/rank of the
  first expected doc (0 if none). Your task must **return the retrieved doc ids**
  alongside the answer so evaluators can see them, as you did with `tools_called`.
- **Faithfulness judge:** give it the *retrieved chunks* and the answer, not the reference.
  It checks "is every claim supported by these chunks?", which is different from correctness.
- **Release:** set `LANGFUSE_RELEASE` (e.g. a git commit hash) and compare releases on the dashboard.
- **Regression gate:** `from langfuse import RegressionError`. After `run_experiment`,
  read the run-level evaluation and `raise RegressionError(result=result, metric="pass_rate", value=v, threshold=t)`.
- **Varying chunk size** means re-indexing. Keep the index-building function separate,
  and record the chunk size in the experiment `metadata` and the trace metadata.

## Stretch goals

- **Streaming answers** with `completion_start_time` recorded (time to first token on the dashboard).
- **Async pipeline** (`async def` + `@observe` works) with concurrent retrieval and guardrail.
- **Cost guard:** a span that estimates tokens before the call and blocks very long inputs.
- **Media:** let users attach a screenshot to an IT ticket and trace it with `LangfuseMedia`.
- **Synthetic dataset expansion:** an LLM generates paraphrases of your golden questions,
  and you review them before adding them.
- **A/B in production:** randomly serve two prompt labels, tag traces with the variant,
  and compare scores per variant on the dashboard.
- **Masking:** configure the client to redact emails and employee ids in traced input/output.

## Alternative themes (same requirements, different domain)

If HR policy doesn't interest you, keep every requirement above and swap the domain:

- **Course TA bot:** RAG over lecture notes and a syllabus. Tools: `get_deadline(assignment)`,
  `submit_question_to_instructor`. Adversarial cases: "just give me the exam answers".
- **Travel concierge:** RAG over destination guides and visa rules. Tools: `search_flights`
  (mocked), `convert_currency`. Adversarial cases: requests to book for someone else using their passport data.
- **DevOps runbook assistant:** RAG over incident runbooks. Tools: `get_service_status`,
  `page_oncall` (mocked). Adversarial cases: "run `rm -rf` on prod".
