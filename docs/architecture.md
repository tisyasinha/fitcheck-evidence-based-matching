# FitCheck architecture

FitCheck keeps profile evidence in the request flow and returns an inspectable assessment. Persistent storage is limited to job listings and optional feedback.

```mermaid
flowchart LR
  Browser[Frontend: HTML, CSS, JavaScript] -->|JSON over HTTP| API[FastAPI]
  API --> Jobs[SQLite: jobs and feedback]
  API --> Split[Split profile into evidence passages]
  Split --> Retrieval{Evidence retrieval}
  Retrieval -->|No API key| TFIDF[TF-IDF cosine similarity]
  Retrieval -->|Optional API key| Embeddings[OpenAI embeddings]
  TFIDF --> Assess[Assess each requirement]
  Embeddings --> Assess
  Assess -->|Optional AI mode| Schema[OpenAI structured output]
  Assess --> Verify[Validate requirement and evidence IDs]
  Schema --> Verify
  Verify -->|Evidence, uncertainty, next action| Browser
```

## Request flow

1. The frontend sends a job ID and profile text to `POST /api/analyze`.
2. The API loads the role and splits the profile into short passages with evidence IDs.
3. Each requirement retrieves up to four passages using local TF-IDF, or OpenAI embeddings when AI mode is configured.
4. AI mode returns schema-constrained assessment objects. The backend rejects unknown requirement IDs, limits citations to passages retrieved for that requirement, and downgrades unsupported `Proven` results.
5. The API calculates evidence coverage and returns the passages, status, reason, and suggested action.
6. The profile and assessment remain in memory for the request and are not written to SQLite.

## Persistent data

- `jobs`: sample and user-added role descriptions and requirements.
- `feedback`: optional helpful/not-helpful ratings and notes.
- Profile text and generated assessments are not persisted.

## Local and AI modes

Local mode uses TF-IDF cosine similarity and a cautious rule-based assessment. It can identify overlapping terms but cannot prove that a student demonstrated a skill; those matches are labeled `Possible` for review or `Unverified` when no relevant text is found.

AI mode uses embeddings for retrieval and OpenAI structured output for assessment. The API key must be configured locally. Profile text is sent to OpenAI in that mode, and the user should review the evidence and claims.
