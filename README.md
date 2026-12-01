# FitCheck

**Job matching with evidence behind every claim.** FitCheck checks a student's project and experience notes against a role's requirements, cites the passages it used, flags uncertainty, and suggests a concrete next step.

It is designed for career exploration, not as a hiring prediction. The included job listings are illustrative demo data, not live vacancies.

## Features

- **Evidence trail:** every assessment can point to a specific profile passage.
- **Honest uncertainty:** results are marked **Proven**, **Possible**, or **Unverified**. Local keyword mode never claims proof from word overlap alone.
- **Actionable gaps:** each requirement includes a practical next action and, when useful, a follow-up question.
- **Two retrieval modes:** local TF-IDF works without an API key; optional OpenAI embeddings can retrieve semantically related passages.
- **Structured AI assessment:** optional OpenAI Responses API output is constrained to a JSON schema, and evidence IDs are checked by the backend.
- **Privacy by default:** profile text and analysis results are not stored. SQLite stores job listings and optional feedback only.
- **Evaluation starter set:** eight hand-labeled examples and a script for retrieval recall and cautious abstention.
- **Deployable:** Dockerfile and Compose configuration are included.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Responsive HTML, CSS, and JavaScript |
| Backend | Python 3.11+, FastAPI, Pydantic, Uvicorn |
| Database | SQLite with parameterized queries |
| Retrieval | Local TF-IDF cosine similarity; optional OpenAI embeddings |
| Structured assessment | Optional OpenAI Responses API with JSON Schema output |
| Packaging | Docker and Docker Compose |

## Repository layout

```text
fitcheck/
├── backend/
│   └── app/             # API routes, configuration, data access, retrieval, assessment
├── frontend/
│   └── static/          # Browser UI, styles, and client-side behavior
├── database/            # SQLite runtime data (ignored by Git) and data notes
├── docs/                # Architecture and API notes
├── evaluation/          # Small hand-labeled baseline cases
├── scripts/             # Local evaluation command
├── Dockerfile
├── compose.yaml
├── requirements.txt
└── requirements-ai.txt  # Optional OpenAI dependency
```

## Run locally on Windows

Use Python 3.11 or newer. In PowerShell, from the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --app-dir backend --reload
```

Open `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

If PowerShell blocks activation, use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

## Enable OpenAI embeddings and AI assessment

Local mode needs no API key. To enable AI mode, install the optional dependency:

```powershell
python -m pip install -r requirements-ai.txt
```

Add your API key and model names to `.env`, then restart the server:

```dotenv
OPENAI_API_KEY=your-key-here
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

In AI mode, profile text is sent to OpenAI for the analysis request. FitCheck does not save it. API usage may incur charges. Keep `.env` private; it is excluded from Git.

## Run with Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

The app is available at `http://localhost:8000`. Docker installs the optional AI dependency, but AI mode still requires an API key in `.env`. SQLite data persists in the `fitcheck-data` volume.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Check service status |
| `GET` | `/api/meta` | Read AI and privacy mode information |
| `GET` | `/api/jobs` | List sample and user-added roles |
| `POST` | `/api/jobs` | Save a role and its requirements |
| `POST` | `/api/analyze` | Retrieve evidence and assess each requirement |
| `POST` | `/api/feedback` | Save an optional helpful/not-helpful rating |

See the [architecture notes](docs/architecture.md), [API reference](docs/api.md), and live API docs at `/docs` after starting the server.

## Evaluate the local baseline

From the repository root, after installing the core dependencies:

```powershell
python -m scripts.evaluate_baseline
```

The script reports evidence recall at 3, local status agreement, and unsupported **Proven** claims. This starter set is intentionally small; expand it before presenting its measurements as meaningful. It is a development baseline, not a validated benchmark.

## Deployment status

The project includes Docker instructions but does not currently have a hosted public demo. FitCheck is a career exploration aid, not a hiring decision tool. Review the source passages and suggested actions yourself.

