# Contributing

Thanks for taking an interest in FitCheck.

## Development setup

1. Create a Python 3.11+ virtual environment.
2. Install the core dependencies with `python -m pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` if you need local configuration.
4. Start the app with `uvicorn app.main:app --app-dir backend --reload` from the repository root.

## Project conventions

- Keep profile text out of persistent storage.
- Keep sample data clearly labeled as illustrative.
- Keep retrieval citations tied to the actual profile passages supplied in the request.
- Update the README or architecture notes when behavior or setup changes.
- Never commit `.env`, database files, virtual environments, or user profile data.

