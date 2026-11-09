# Fair-RAG backend


## Run

Only Docker is needed on the machine.

```
cp .env.example .env        # add OPENAI_API_KEY
docker compose up -d --build
```

Web UI: http://localhost:3100 (change the port with `WEB_PORT` in `.env`).
Swagger UI: http://localhost:8000/docs. ReDoc: http://localhost:8000/redoc.

The UI in `web/` is a React app served by nginx, which proxies `/api/` to the API container. It has
pages for asking (streamed), comparing the baseline with the fair ranker, exposure from the ledger,
experiments with the validation gates, run audit trails, and an evidence page that maps every
requirement to where it can be checked. See `web/README.md`.

With the local NLI attribution model baked into the image:

```
docker compose --profile nli up -d --build
```

Development with hot reload, and the runner for tests and the evaluation commands:

```
docker compose --profile dev up
docker compose run --rm dev pytest
docker compose run --rm dev ruff check .
```

State (SQLite ledger, pool snapshots) lives in the `fairrag-data` volume. `docker compose down`
keeps it, `docker compose down -v` wipes it.

## Try it

The course chat body works unchanged:

```
curl -s localhost:8000/ask -H 'content-type: application/json' \
  -d '{"message":"social media and mental health","use_rag":true,"max_tokens":1000,"temperature":0.7}'
```

Ranking only, no LLM call, with 200 sampled rankings and the exposure metrics:

```
curl -s localhost:8000/rank/preview -H 'content-type: application/json' \
  -d '{"message":"social media and mental health","preset":"fair","n_samples":200,"config":{"alpha":2}}'
```

Streaming over WebSocket: see `docs/websocket.md`.

## Endpoints

| Method and path | Purpose |
|---|---|
| `POST /ask` | Grounded answer, citations, every source with status cited / in_context / cut |
| `WS /ask/ws/{session_id}` | Same, token by token |
| `POST /rank/preview` | Rank without generating; inclusion rates and EE-D / EE-R |
| `GET /exposure?query=` | Per-provider exposure from the ledger for a query |
| `GET /exposure/queries` | Queries seen and run counts |
| `GET /runs/{run_id}` | Full trace of one answer |
| `POST /experiments` | Start a repeated-query experiment (admin token if set) |
| `GET /experiments`, `/{id}`, `/{id}/results`, `/{id}/summary` | Status, raw rows, statistics and the recommended alpha |
| `GET /config/defaults`, `/presets`, `/schema` | Parameter reference |
| `GET /health`, `/health/detailed` | Liveness; upstream, llm, db, rank latency |

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `UPSTREAM_BASE_URL` | `http://193.166.24.186:7000` | course search API |
| `UPSTREAM_TIMEOUT_S` | `20` | per request |
| `SNAPSHOT_DIR` | `data/snapshots` | pool cache |
| `DATABASE_URL` | `sqlite:///data/ledger.db` | |
| `OPENAI_API_KEY` | | required |
| `OPENAI_BASE_URL` | empty | any OpenAI-compatible server, empty for api.openai.com |
| `OPENAI_MODEL` | `gpt-4.1-mini` | generator |
| `JUDGE_MODEL` | `gpt-4.1` | usefulness labels and answer quality |
| `NLI_ENABLED` | `false` | entailment check for citations |
| `NLI_MODEL` | `roberta-large-mnli` | `cross-encoder/nli-distilroberta-base` is a small alternative |
| `ADMIN_TOKEN` | empty | required in `X-Admin-Token` for `POST /experiments` when set |
| `DEFAULT_PRESET` | `fair` | preset used when a request names none |

Per-request parameters (pool size, dedup, candidate unit, strategy, alpha, normalisation, seed,
top_k, model, temperature, max tokens, prompt variant, attribution) are documented with their
bounds at `GET /config/schema`. Presets: `baseline` (deterministic), `fair` (alpha 2), `uniform`
(alpha 0), `demo`.

## Evaluation

`docs/evaluation.md` has the commands. In short:

```
docker compose run --rm dev python scripts/snapshot_queries.py
docker compose run --rm dev python -m app.eval.sweep --config app/eval/configs/alpha_sweep.yaml --name alpha
docker compose run --rm dev python -m app.eval.report --experiment <id> --out results/
```

## Layout

```
app/
  main.py settings.py config.py errors.py
  routers/      HTTP and WebSocket endpoints
  services/     ask, rank preview, exposure, labels, judge, experiments
  retrieval/    course API client (two GET endpoints only), snapshots, candidate builder
  ranking/      normalisation, Plackett-Luce sampler, rank step
  generation/   course prompt, OpenAI adapter, citation parser
  attribution/  NLI checker
  metrics/      exposure, attribution, statistics
  ledger/       SQLite models and queries
  eval/         benchmark queries, config grids, sweep / report / agreement commands
tests/          pytest, fixtures recorded from the course API
docs/           openapi.json, websocket.md, evaluation.md
```
