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

## v1 model

`model_v1.json` holds the group v1 model's fitted coefficients, produced by `ml/v1/fit_v1.py` in the model repo (no fitting code here). The page form posts one DIBBS line to `/predict`; the app predicts the winning unit price and applies the decision rule: bid 3% under the predicted price, but only if that is at least landed cost + 5%, otherwise no bid. The database sample still shows when DATABASE_URL is set.
