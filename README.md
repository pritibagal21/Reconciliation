# Ledger — Historical Data Reconciliation System

Track every version of a dataset, see exactly what changed between any two
uploads, and reconcile records at the row level — matched, updated, inserted,
deleted — with CSV exports for each bucket.

Upload → clean → compare → reconcile → **ask about it in plain English.**

A local semantic AI layer turns every completed comparison's technical
reports into business-friendly summaries, and a chatbot answers natural
language questions about reconciliation history — grounded in exact data
from PostgreSQL, not model guesses. No auth, no cloud AI: everything runs
locally via Ollama and Sentence Transformers, with PostgreSQL (via pgvector)
doubling as the vector store.

## How it works

```
Upload File A  ─────▶  Version 1
Upload File B  ─────▶  Version 2  ─────▶  Comparison 1 (V1 → V2)
Upload File C  ─────▶  Version 3  ─────▶  Comparison 2 (V2 → V3)
   ...                                          ...
```

Every file you upload under a dataset name becomes the next version of that
dataset. The moment a second version exists, the system automatically:

1. Runs **EDA** on the newly uploaded (and cleaned) data
2. Runs **automatic cleaning** and logs every action taken
3. Runs a **comparative EDA** between the previous version and the new one
4. Runs **row-level reconciliation** and stores matched / updated / inserted /
   deleted records individually, ready to download as CSV

## Tech stack

| Layer      | Technology                                   |
|------------|-----------------------------------------------|
| Frontend   | React 18, Vite, Tailwind CSS, React Router     |
| Backend    | FastAPI, SQLAlchemy, Pandas                    |
| Database   | PostgreSQL 16 + pgvector (relational + vector) |
| Local AI   | Ollama (Llama 3 / Mistral), Sentence Transformers |
| Deployment | Docker, Docker Compose, nginx (static serving) |

## Running it

```bash
docker compose up --build
```

Then pull a local model for the AI layer (one-time, ~4-5GB download):

```bash
docker compose exec ollama ollama pull llama3
```

- Frontend: http://localhost:3000
- Backend API docs (Swagger): http://localhost:8000/docs
- Postgres: exposed on host port `5433` (container port `5432`)
- Ollama: exposed on host port `11434`

Until a model is pulled (or if Ollama is unreachable), the AI layer
automatically falls back to deterministic, template-based summaries built
directly from the report data — the chatbot and AI Insights panel keep
working, just without LLM-generated prose. Embeddings work the same way: if
Sentence Transformers weights aren't available, the chatbot falls back to
keyword search over stored summaries.

The frontend container's nginx proxies `/api/*` to the backend service, so no
extra configuration is needed.

To stop:

```bash
docker compose down
```

To also wipe the database and uploaded files:

```bash
docker compose down -v
```

## Running without Docker (optional, for local development)

**Backend**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql://recon_user:recon_pass@localhost:5433/recon_db
uvicorn app.main:app --reload
```

**Frontend**
```bash
cd frontend
npm install
npm run dev
```

(You'll still need Postgres running somewhere — `docker compose up db` is the
easiest way to get one, and it must have the `vector` extension available,
which the `pgvector/pgvector:pg16` image already provides.)

For the AI layer locally without Docker, also run Ollama separately
(`ollama serve`, then `ollama pull llama3`) and point `OLLAMA_BASE_URL` at
it (defaults to `http://ollama:11434`, which only resolves inside Docker —
use `http://localhost:11434` outside Docker). Without it, the AI layer
automatically falls back to template-based summaries.

## Data model

| Table                | Purpose                                                        |
|-----------------------|-----------------------------------------------------------------|
| `datasets`            | Logical dataset (a name you upload versions under)             |
| `versions`             | One row per uploaded file: version number, filename, timestamp |
| `eda_reports`         | Rows, columns, dtypes, missing values, duplicates, quality score, per version |
| `cleaning_logs`       | Actions taken during automatic cleaning, per version            |
| `comparisons`         | A source-version → target-version pairing                       |
| `comparative_reports` | Row/column/missing/duplicate/schema/quality diffs for a comparison |
| `reconciliation`      | Summary counts + detected key column for a comparison           |
| `matched_records`     | Rows identical in source and target                              |
| `updated_records`     | Rows present in both but with changed field values               |
| `inserted_records`    | Rows only present in the target version                          |
| `deleted_records`     | Rows only present in the source version                          |
| `ai_summaries`        | AI-generated summaries (6 document types per comparison) + pgvector embeddings + metadata |

## EDA (per version)

- Row / column counts
- Per-column datatype detection (integer, float, date, boolean, string)
- Missing value counts, per column and total
- Duplicate row count
- Memory usage
- A quality score (0–100) weighted on completeness (65%) and row uniqueness (35%)

## Automatic cleaning (per version, before EDA is finalized)

Runs in this order and is fully logged:

1. Trim whitespace on all text fields
2. Standardize detected date columns to `YYYY-MM-DD`
3. Normalize strings (collapse repeated internal whitespace)
4. Convert detected numeric columns to a proper numeric dtype
5. Fill missing values (median for numeric, mode for boolean, `"Unknown"` for
   text/date)
6. Drop exact duplicate rows

The cleaned file is what gets stored, compared, and reconciled — the cleaning
log records what was done so the transformation stays auditable.

## Reconciliation logic

The engine looks for a natural key column shared by both versions — a column
named `id`, or ending in `id`/`_id`, that is unique and fully populated in
both versions. If one is found:

- **Matched**: same key, all shared columns identical
- **Updated**: same key, at least one shared column differs (changed fields
  are recorded individually)
- **Inserted**: key exists only in the target version
- **Deleted**: key exists only in the source version

If no reliable key column exists, the engine falls back to a full-row hash
over the shared columns. In that mode, a changed row surfaces as one deleted
row + one inserted row rather than an "updated" row, since there's no stable
identity to anchor the update to — this is disclosed in the UI as `key
strategy: full-row hash`.

## Semantic AI layer

After a comparison completes, a background task:

1. Retrieves the EDA, cleaning, comparative, and reconciliation reports for
   that comparison directly from PostgreSQL (exact data).
2. Asks a local LLM (via Ollama) to turn them into six documents:
   **executive summary, business summary, technical summary, data quality
   summary, recommendations, trend analysis.**
3. Stores each document in `ai_summaries`, along with a Sentence
   Transformers embedding (in the same row, via a pgvector column) and
   metadata (comparison id, dataset id, version, document type, timestamp).

### Chatbot

The **Assistant** page answers questions like *"Explain comparison 5"*,
*"Which versions had poor data quality?"*, or *"How has customer data
evolved?"* using this flow:

```
question → embed question → pgvector similarity search over ai_summaries
        → extract comparison IDs from the matched summaries
        → fetch the EXACT reports for those comparisons from PostgreSQL
        → send summaries + exact reports as context to the local LLM
        → return the answer, with links back to the source comparisons
```

Vector search is only ever used to find which summaries (and therefore which
comparisons) are relevant — it never substitutes for exact data. All counts
and figures in an answer are pulled fresh from the relational tables.

Everything runs locally: Ollama for generation, Sentence Transformers for
embeddings, PostgreSQL/pgvector for storage and similarity search. No
OpenAI API, no cloud dependency.

## Pages

- **Dashboard** — dataset overview, average quality score, recent comparisons
- **Upload** — drag-and-drop one or more CSV/Excel files onto a dataset name
- **History** — every comparison ever generated
- **Dataset detail** — version ladder with per-version EDA + cleaning report
- **Comparison detail** — comparative EDA, reconciliation counts, a
  matched/updated/inserted/deleted record browser, CSV downloads for each,
  and an **AI Insights** panel with the six generated summaries
- **Assistant** — chatbot for natural-language questions across reconciliation history

## API reference

| Method | Path                                             | Purpose                          |
|--------|---------------------------------------------------|-----------------------------------|
| POST   | `/api/upload`                                     | Upload one or more files for a dataset |
| GET    | `/api/datasets`                                   | List datasets with summary stats  |
| GET    | `/api/datasets/{id}`                              | Dataset detail with all versions  |
| GET    | `/api/datasets/{id}/versions/{version_id}`        | Single version detail             |
| GET    | `/api/comparisons`                                | List comparisons (optionally `?dataset_id=`) |
| GET    | `/api/comparisons/{id}`                           | Full comparison report            |
| GET    | `/api/comparisons/{id}/records/{type}`            | Paginated records (`matched`/`updated`/`inserted`/`deleted`) |
| GET    | `/api/comparisons/{id}/download/{type}`           | CSV download for a record bucket  |
| GET    | `/api/ai/status`                                  | Whether Ollama / the embedding model are reachable |
| POST   | `/api/ai/comparisons/{id}/generate`               | Generate (or `?force=true` regenerate) the 6 AI summaries for a comparison |
| GET    | `/api/ai/comparisons/{id}/summaries`              | Fetch a comparison's AI summaries |
| POST   | `/api/ai/chat`                                    | Ask the chatbot a question (`{question, dataset_id?}`) |

## Explicitly out of scope

Authentication, authorization, login/signup, email, and cloud deployment are
intentionally not part of this system. The AI layer above is local-only by
design — it deliberately excludes any cloud LLM/embedding API.
