# API reference

FastAPI generates the interactive OpenAPI page at `/docs` and the schema at `/openapi.json` while the app is running. This page summarizes the project endpoints.

## `GET /api/health`

Returns `{"status":"ok","service":"fitcheck"}` when the API is running.

## `GET /api/meta`

Returns whether AI mode is enabled and a short privacy note. AI mode requires both an OpenAI API key and the optional OpenAI SDK.

## `GET /api/jobs`

Returns sample and user-added roles, each with an ID, title, company, description, requirement list, and source label.

## `POST /api/jobs`

Request body:

```json
{
  "title": "Backend Intern",
  "company": "Example company",
  "description": "Build services for a student product team.",
  "requirements": [
    "Python backend development",
    "SQL data modeling"
  ]
}
```

Requires a title, a description of at least 20 characters, and at least two requirements. Returns the saved role with its database ID.

## `POST /api/analyze`

Request body:

```json
{
  "job_id": 1,
  "profile_text": "Built a Python API for a course project..."
}
```

Returns an evidence coverage score, counts by status, a summary, retrieval and assessment modes, and one assessment for each requirement. Each assessment includes the requirement text, `proven`/`possible`/`unverified` status, reason, evidence IDs and passages, next action, and optional follow-up question.

The request supports profile text up to 12,000 characters. FitCheck does not store the text or response. If AI mode is enabled, profile text is sent to OpenAI to provide embeddings and structured assessments.

## `POST /api/feedback`

Request body:

```json
{
  "rating": "helpful",
  "note": "The evidence excerpts made the gap clear."
}
```

`rating` must be `helpful` or `not_helpful`. The optional note is limited to 500 characters and is stored in SQLite.

