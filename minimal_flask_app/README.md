# The Invisible Hand minimal Flask application

Pre-integration database skeleton. Displays three rows and three columns from the existing PostgreSQL companies table.

## Local run

Use Python 3.11 or newer.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set DATABASE_URL privately in your shell to the existing PostgreSQL connection string, then run:

```sh
python app.py
```

Open http://localhost:5000.

## Railway

Deploy this repository as a service in the same project as the existing Postgres service. Set DATABASE_URL with a Railway variable reference to that Postgres service's DATABASE_URL. Start with `gunicorn app:app` and generate a public domain.

This is the database-only pre-work stage. Fitted-model inference and decision logic must be integrated in a later commit. Database contents and the deployed connection require verification in the target environment.
