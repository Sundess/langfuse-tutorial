# Self-hosted Langfuse

`docker-compose.yml` is the official file from the Langfuse repo. `.env` (copy it from
`.env.example`) sets the headless-init variables, so on first start you get:

| What           | Value                    |
|----------------|--------------------------|
| UI             | http://localhost:3000    |
| Login          | admin@example.com / password123 |
| Project        | ShopBot                  |
| Public key     | pk-lf-local-learning     |
| Secret key     | sk-lf-local-learning     |

```bash
cd docker
docker compose up -d        # first start pulls ~2-3 GB of images
docker compose logs -f langfuse-web   # wait for "Ready"
docker compose down         # stop (data is kept in volumes)
docker compose down -v      # stop AND wipe all data
```

The passwords in this file are the defaults marked `# CHANGEME`. Fine on your laptop,
not for anything exposed to a network.

---

## Why are there so many services?

`docker compose up` starts **7 containers**: two Langfuse apps, an optional gateway,
and four data stores. Each store does one job it's good at. That's how Langfuse
stays fast while it ingests a lot of traces.

```
      your app (SDK)                         you (browser)
            │ traces, scores, prompts              │
            ▼                                      ▼
 ┌──────────────────────────── langfuse-web :3000 ───────────────────────────┐
 │   UI + public API. Accepts ingestion, answers queries, serves prompts      │
 └──┬──────────────────┬──────────────────────┬──────────────────────┬────────┘
    │ 1. store raw     │ 2. enqueue job       │ reads/writes         │ reads
    ▼    event         ▼                      ▼ settings             ▼ traces
  minio             redis ──────────►  langfuse-worker        clickhouse
 (raw events,      (queue +              3. process event ──────► (traces,
  media, exports)   cache)                  + run evaluators,       observations,
                                            exports, cleanup        scores)
                                                │
                                                └──────► postgres (users, projects,
                                                         keys, prompts, datasets)
```

### The services

| Service | What it is | Its job in Langfuse | Why it's a separate service |
|---|---|---|---|
| **langfuse-web** | The Langfuse Next.js app | The **UI** you log into, and the **public API** the SDK talks to (ingesting traces, fetching prompts, datasets, scores) | It must answer quickly, so it accepts data and hands the heavy work to the worker |
| **langfuse-worker** | A background job runner | Turns raw events into traces and observations, runs **LLM-as-a-judge evaluators**, batch exports, data retention and cleanup | Heavy or slow work doesn't block the UI and API. It can also be scaled separately |
| **postgres** | A relational database | **Transactional data:** users, orgs, projects, API keys, **prompts and versions**, **datasets**, score configs, evaluator settings | This data is small, relational and changes often. Postgres handles that safely |
| **clickhouse** | A columnar analytics database | **Traces, observations and scores**: the high-volume data behind the trace list, filters and dashboards | Millions of rows aggregated quickly ("p95 latency by model last week"). Postgres would be slow at this |
| **redis** | An in-memory store | The **queue** between web and worker, plus **caching** (API keys, prompts, ...) | Fast hand-off of jobs, and keeping hot lookups off the databases |
| **minio** | S3-compatible object storage | **Raw ingested events**, **media** (images/audio attached to traces), **batch exports** | Big blobs belong in object storage, not in a database. Raw events are also kept, so processing can be retried |
| **langfuse-ai-gateway** | An LLM gateway (newer, optional) | Routes model calls through the LLM connections configured in Langfuse, with spend tracking | **Not used in this course.** It starts unconfigured: model calls through it return 503 until it's given a service key |

> Production deployments swap these for managed services: Postgres for RDS or Cloud SQL,
> MinIO for real S3 or GCS, plus managed Redis and ClickHouse. The Langfuse apps don't change.

### What happens to one trace

1. Your script's `@observe` spans are batched by the SDK and sent to **langfuse-web**
   when it flushes.
2. **langfuse-web** checks your API key (cached in **redis**), saves the raw event in
   **minio**, and puts a job on the **redis** queue. Then it replies to the SDK.
3. **langfuse-worker** takes the job, reads the event from **minio**, and writes the
   trace and its observations into **clickhouse**. If an LLM-as-a-judge evaluator matches,
   the worker also schedules and runs it.
4. When you open the trace list, **langfuse-web** queries **clickhouse** for the
   traces and **postgres** for things like project settings and prompt names.

That's why a trace can take a few seconds to show up in the UI: steps 2–3 are
asynchronous.

### When something is broken

| Symptom | Likely culprit | Check |
|---|---|---|
| UI won't load at :3000 | `langfuse-web`, or a database it waits on | `docker compose ps`, `docker compose logs langfuse-web` |
| SDK sends fine, but traces never appear | `langfuse-worker`, `redis` or `clickhouse` | `docker compose logs langfuse-worker` |
| Login, prompts or datasets fail | `postgres` | `docker compose logs postgres` |
| Media/image uploads fail | `minio` (port 9090 must be reachable from your app) | `docker compose logs minio` |
| Managed evaluators never run | `langfuse-worker`, or no LLM connection set up in the UI | worker logs |

Both Langfuse apps wait for the four data stores to report healthy before they start.
After `docker compose up -d`, give it a minute.

### Ports

| Port | Service | Reachable from |
|---|---|---|
| 3000 | langfuse-web (UI + API) | your machine and network |
| 3030 | langfuse-worker | localhost only |
| 3031 | langfuse-ai-gateway | your machine and network |
| 5432 | postgres | localhost only |
| 6379 | redis | localhost only |
| 8123, 9000 | clickhouse (HTTP, native) | localhost only |
| 9090 | minio (S3 API) | your machine and network |
| 9091 | minio console | localhost only |

### Where the data lives

Postgres, ClickHouse and MinIO keep their data in **Docker volumes**, so it survives
`docker compose down` and restarts. `docker compose down -v` deletes the volumes,
which means **all** traces, prompts, datasets and users are gone. Use it when you want a
completely fresh start. The headless-init values in `.env` then recreate the project and
keys on the next `up`.
