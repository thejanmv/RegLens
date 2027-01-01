# RegLens

Ask a question about Australian prudential regulation and get a short answer with the exact
clause, or a clear "not found in the documents".

**Status: in progress.** Four APRA documents and two invented internal policies are loaded.
Ingestion, search, access control, `/ask` and the web page are built and tested. Not done yet: a run
against the live model, answer-quality results, tracing, CI and deployment.

## Results so far

Search only, on 30 answerable questions ([details and misses](evals/results/retrieval.md)):

| Search | Right clause in top 5 | Right clause first |
|---|---|---|
| Vector only (baseline) | 22/30 (73%) | 15/30 (50%) |
| Hybrid + rerank | 27/30 (90%) | 21/30 (70%) |

With 30 questions, one question moves a score by about 3 points.

AI-generated summaries of public documents. Not legal advice.

## Run it locally

Needs Docker and [uv](https://docs.astral.sh/uv/).

```bash
git config core.hooksPath .githooks   # blocks commits that contain keys
cp .env.example .env        # add GROQ_API_KEY
docker compose up -d --wait
uv run reglens-ingest       # reports any document missing from corpus/raw
uv run uvicorn reglens.api:app
```

Then open http://localhost:8000.

## Test it

```bash
docker compose exec db createdb -U reglens reglens_test
TEST_DATABASE_URL=postgresql://reglens:reglens@localhost:5433/reglens_test uv run pytest
```

Without `TEST_DATABASE_URL`, the database tests are skipped. To measure search again:

```bash
uv run python evals/run_retrieval.py
```

See [decisions](docs/decisions.md) and [source documents](docs/corpus.md).
