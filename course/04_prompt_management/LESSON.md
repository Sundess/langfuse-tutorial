# Lesson 04: Prompt management

> **Files for this lesson**
>
> | File | What you do |
> |---|---|
> | **`course/04_prompt_management/exercise.py`** | **edit:** TODOs `L04.1`–`L04.4`, then `L04.6` (`L04.2` is a bonus) |
> | **`shopbot/agent.py`** | **edit:** TODO `L04.5` (between `L04.4` and `L04.6`), plus the `prompt=` part of `L03.5` |
> | `shopbot/content/prompt_texts.py` | read only: the prompt texts you'll upload to Langfuse |
> | Langfuse UI | UI tasks `L04.U1`–`L04.U4` (in the exercise docstring) |
> | `tests/test_l04_prompt_management.py` | run it, don't edit |
> | `solutions/course/04_prompt_management/exercise.py`, `solutions/shopbot/agent.py` | the answers: look only if you're stuck |

## Why it matters

Prompts are the most-changed "code" in an LLM app, and they're usually stuck in
string literals. That means:

- every wording tweak needs a code change, review and deploy
- non-engineers (PMs, domain experts) can't iterate on them
- nobody knows which prompt produced last Tuesday's bad answer
- rollback means a revert and another deploy

Langfuse Prompt Management moves prompts into a versioned store that your app
reads at runtime, and links every LLM call to the exact version that produced it.

## Concepts

### Name, version, label

```
prompt "shopbot-system"
  v1  ─── labels: production
  v2  ─── labels: staging
  v3  ─── labels: latest          ← "latest" is automatic: always the newest version
```

- **Name:** the identity (`shopbot-system`).
- **Version:** an immutable snapshot (1, 2, 3, ...). Every save creates a new version,
  like a git commit. Versions are never edited in place.
- **Label:** a movable pointer to a version, like a git branch or tag. You decide
  what labels mean. The convention is `production` (what users get), `staging`, and
  per-experiment labels.

Your code asks for a **label**, never a hard-coded version:

```python
prompt = langfuse.get_prompt("shopbot-system", label="production")
```

So **deploying a prompt = moving a label** in the UI. **Rolling back = moving it
back.** No code change, no deploy.

If you pass neither label nor version, you get `production`.

### Text vs chat prompts

| Type | Content | Use with |
|---|---|---|
| `text` | one string | system instructions, completion-style prompts |
| `chat` | a list of `{role, content}` messages (optionally with placeholders for injecting history) | chat APIs where you want several fixed messages |

We use `text` prompts. Gemini takes the system prompt as one string.

### Variables

Prompts use `{{double_braces}}` for variables:

```
You are the support agent for {{store_name}}. Today is {{date}}.
```

`prompt.compile(store_name="Acme", date="2026-11-25")` fills them in.
`prompt.variables` lists the variables in the template.

### Config

Each version can carry arbitrary JSON **config**, typically model settings:

```json
{"model": "gemini-3.5-flash-lite", "temperature": 0.2}
```

Your code reads `prompt.config`, so a new prompt version can also switch the model
or temperature, still without a deploy.

### Caching and availability

`get_prompt` is designed to be called on **every request**:

- The SDK caches each prompt in memory (default TTL **60 s**, changeable with
  `cache_ttl_seconds=` or `LANGFUSE_PROMPT_CACHE_DEFAULT_TTL_SECONDS`).
- When the cache entry expires, you still get the cached version straight away while
  the SDK refreshes it in the background. Your requests never wait on Langfuse once warm.
- If Langfuse is unreachable and nothing is cached (e.g. a cold start), it uses the
  **`fallback`** you passed. Without a fallback, it raises.
- `cache_ttl_seconds=0` disables caching. Useful in scripts and tests where you want
  the very latest. Don't use it in production.

So after you move a label in the UI, a running app picks it up within about 60 s.

### Linking prompts to generations

Pass the prompt object to the generation (`prompt=prompt`). Langfuse records which
prompt name and version produced each LLM call, and the prompt page then shows
**metrics per version**: number of uses, latency, cost, and the scores of linked traces.
That's how you see that v3 is slower but scores higher.

**Fallback prompts are not linked** (`prompt.is_fallback == True`). They aren't a
version in Langfuse, and linking them would attribute those calls to a version that
didn't produce them.

### Other features worth knowing

- **Commit message:** describe why a version exists (`commit_message=`).
- **Tags:** organise prompts (`tags=["support"]`).
- **Diffs:** the UI diffs any two versions.
- **Playground:** open a prompt or generation in the Playground, edit, run, and save as a new version.
- **Composability:** a prompt can reference another prompt, to share common
  instruction blocks. See the Langfuse docs.
- **Protected labels / permissions:** restrict who can move `production` (team setups).

## The code you need

### Create a version

**Where it runs:** a seed script, a notebook while you experiment, or a throwaway
script you run once. People also create versions by hand in the Langfuse UI. Your app
never creates prompts.

```python
langfuse.create_prompt(
    name="email-writer",
    type="text",
    prompt="Write a {{tone}} email to {{recipient}} about {{topic}}.",
    labels=["staging"],  # labels this new version gets
    config={"model": "gemini-3.5-flash-lite", "temperature": 0.7},
    commit_message="more formal default tone",
)
```

Calling this again with the same name creates **another version**, even if the text
is identical. That's why the exercise asks you to make seeding idempotent.

### Fetch

**Where it runs:** your app (the backend), on every request that needs the prompt.
`get_prompt` is cached (60 s by default), so this doesn't call Langfuse every time.

```python
p = langfuse.get_prompt("email-writer", label="production")  # by label
p = langfuse.get_prompt("email-writer", version=3)  # pin a version
p = langfuse.get_prompt("email-writer", label="latest")  # newest
p = langfuse.get_prompt("email-writer", cache_ttl_seconds=0)  # no cache
p = langfuse.get_prompt("email-writer", fallback="Write an email about {{topic}}.")
```

Fetching a prompt that doesn't exist raises, unless you gave a `fallback`.

Create and fetch are split on purpose: whoever edits a prompt (in a script or the UI)
changes what the app uses without a redeploy, just by moving the `production` label.

### Use

```python
p.version  # 3
p.prompt  # raw template text
p.variables  # ["tone", "recipient", "topic"]
p.config  # {"model": ..., "temperature": ...}
p.labels  # ["production", "latest"]
p.is_fallback  # True if the fallback was used
text = p.compile(tone="friendly", recipient="Sam", topic="the launch")
```

### Link to the generation

```python
generate(..., prompt=None if p.is_fallback else p)
```

Alternative: `propagate_attributes(prompt=p)` links every generation created inside the
block. That's useful with auto-instrumented SDKs where you don't create the generation yourself.

### Move labels from code (usually done in the UI)

```python
langfuse.update_prompt(name="email-writer", version=3, new_labels=["production"])
```

## Your task

Do the TODOs in number order. `L04.5` is in a different file, because it changes the agent itself.

1. **`course/04_prompt_management/exercise.py`**, TODOs `L04.1`–`L04.4` (`L04.2` is a bonus):
   create the prompts in Langfuse, then fetch them.
2. **`shopbot/agent.py` TODO `L04.5`**: make `load_system_prompt` use Langfuse, then
   delete `_LocalPrompt`. Also do the `prompt=` part of `L03.5`. This needs the prompts
   from step 1 to exist.
3. Back in the exercise, TODO `L04.6`: run the agent with both prompt versions. Run: `uv run python -m course.04_prompt_management.exercise`
4. Test: `uv run pytest tests/test_l04_prompt_management.py`
5. Do the **UI tasks `L04.U1`–`L04.U4`** from the exercise docstring. **`L04.U3` matters most.**

## Check it in the UI

- **Prompts → shopbot-system:** two versions with their labels. Open the diff.
- Open a generation from the `prompt-compare` traces. It shows the linked prompt
  name and version. Click through to the prompt.
- On the prompt page, the per-version metrics and linked generations.
- After `L04.U3`: `main.py` behaves differently (v2 is strict about tools) and
  you didn't touch any code.

## Common mistakes

| Symptom | Cause |
|---|---|
| A new version on every run | `create_prompt` without an existence check |
| Label change not picked up | the 60 s cache; wait, or use `cache_ttl_seconds=0` in scripts |
| `{{store_name}}` appears literally in the output | forgot `.compile(...)` |
| Generations not linked | passed nothing, or a fallback prompt |
| Error: version and label | you can't pass both |

## Self-check

1. How do you roll back a bad prompt in production?
2. Langfuse goes down for 10 minutes. What happens to a warm app? To a freshly started one?
3. Why read the model and temperature from `prompt.config`?
4. Why aren't fallback prompts linked?

<details><summary>Answers</summary>

1. Move the `production` label back to the previous version in the UI. Running apps
   pick it up within the cache TTL.
2. A warm app keeps serving its cached prompts, because a stale cache is used while
   refresh fails. A cold-started app has no cache, so it uses the `fallback` (or raises if there is none).
3. So one prompt version captures *all* behaviour-relevant settings. A new version
   can change the model or temperature without a deploy, and experiments compare them as one unit.
4. A fallback isn't a version in Langfuse. Linking it would wrongly attribute those
   calls (and their scores) to a version that didn't produce them.
</details>
