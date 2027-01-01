# RegLens

Ask a question about Australian prudential regulation and get a short answer with the exact
clause, or a clear "not found in the documents".

**Status: working, run locally.** Four APRA documents and two invented internal policies are loaded.
Ingestion, search, access control, `/ask`, the web page, the answer tests, tracing, CI and the container image are built.
It ran privately on Google Cloud Run for a short demo on 2027-01-01 and was then taken down
([details](docs/deployment.md)).

## Results so far

### Search

On 30 answerable questions ([details and misses](evals/results/retrieval.md)):

| Search | Right clause in top 5 | Right clause first |
|---|---|---|
| Vector only (baseline) | 22/30 (73%) | 15/30 (50%) |
| Hybrid + rerank | 27/30 (90%) | 21/30 (70%) |

### Answers

All 40 questions, 10 of which should be declined ([current run](evals/results/answers.md),
[first run](evals/results/answers-first-run.md)):

| Measure | First run | After fixes |
|---|---|---|
| Declined when it should | 10/10 | 10/10 |
| Answered when it should | 23/30 | 29/30 |
| Cites an expected clause | 20/23 | 27/29 |
| Supported by its citations, marked by a model | 23/23 | 29/29 |
| Supported by its citations, read by the developer's AI assistant | 22/23 | 28/29 |

In the first run the quote check blocked seven answers that looked right. Footnote numbers were
stuck inside sentences in the PDFs, and the model shortened quotes or named the wrong passage. The
fixes: clean the footnotes, ask for exact unbroken quotes, and point a real quote at the passage it
is in. A quote must still match the text word for word.

How far to trust these numbers:

- **The fixes were made after seeing these questions**, so the second column is optimistic. There
  is no held-out set yet.
- The marking model missed a problem in both runs. It is a smaller model from the same family as
  the one that answers. In the current run, `cps234-06` lists examples of an incident instead of
  giving the definition in CPS 234 paragraph 12, and blurs what counts.
- The current run was done in two parts. It stopped at question 18 because long answers were cut
  off; the length limit was raised and the run continued.
- With 30 questions, one question moves a score by about 3 points.

## What it looks like running

**The question page** says it is an AI system and what it covers, and offers three questions to try.
The last one should be declined, because CPS 234 sets no password length.

![RegLens question page with a question box, three example questions and a notice that it is an AI system](docs/images/question-page.png)

**An answer from the live service on Google Cloud**, with the clause and the exact words it relies on:

![RegLens answering that a cyber security incident must be reported within 72 hours, quoting CPS 234 paragraph 35](docs/images/cited-answer.png)

**The service on Cloud Run in Sydney**, private and limited to one instance:

![Google Cloud Run page for the reglens service, showing it healthy in australia-southeast1](docs/images/cloud-run.png)

**Every question is traced in Langfuse.** Identifiers are removed first: the email address typed into
this test question was recorded only as `[EMAIL]`.

![Langfuse trace list showing one question, with the email address replaced by a placeholder, and its answer](docs/images/langfuse-trace.png)

**The documents are stored clause by clause in Postgres on Neon**, 231 passages in all, each with its
source, version and clause.

![Neon table view of the chunks table, showing passages from APRA CPG 230 with their source and page](docs/images/neon-chunks.png)

AI-generated summaries of public documents. Not legal advice.

## Run it locally

Needs Docker and [uv](https://docs.astral.sh/uv/).

```bash
git config core.hooksPath .githooks   # blocks commits that contain keys
cp .env.example .env        # add GROQ_API_KEY; the Langfuse keys are optional
docker compose up -d --wait
uv run reglens-ingest       # reports any document missing from corpus/raw
uv run uvicorn reglens.api:app
```

Then open http://localhost:8000.

## Run it as a container

```bash
docker build -t reglens .
docker run --rm --env-file .env -p 127.0.0.1:8080:8080 reglens
```

`DATABASE_URL` must be reachable from inside the container: a hosted database works, `localhost` does
not. The image holds the code and search models only. Keys are passed in when it starts.

Measured on a laptop on 2027-01-01, limited to 1 CPU and 1 GB, one question each: ready in 2.3 s,
peak memory 365 MB (457 MB for the amd64 image, which was emulated). The amd64 image is about 275 MB
compressed.

## Test it

```bash
docker compose exec db createdb -U reglens reglens_test
TEST_DATABASE_URL=postgresql://reglens:reglens@localhost:5433/reglens_test uv run pytest
```

Without `TEST_DATABASE_URL`, the database tests are skipped. GitHub runs these tests on every push,
with a scan for leaked keys and for known problems in packages. It does not have the APRA PDFs, so
the test that checks expected clauses against the real text runs only on a computer that does. To measure again:

```bash
uv run python evals/run_retrieval.py   # search only, no model calls
uv run python evals/run_answers.py     # uses up to 80 of Groq's free daily requests
```

See [decisions](docs/decisions.md) and [source documents](docs/corpus.md).
