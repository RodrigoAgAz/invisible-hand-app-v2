# The Invisible Hand: app

Single-page Flask app: a plain HTML/JavaScript page, a Flask backend, and the team's Postgres database.
The page shows three rows from the `companies` table and runs the group v1 model: enter one DIBBS line,
press the button, and the app predicts the winning unit price and recommends bid or no bid.

- `app.py`: Flask backend. `GET /` serves the page, `GET /api/sample` returns the database sample,
  `POST /api/predict` runs the model.
- `static/index.html`: the page (plain HTML and JavaScript).
- `model/`: the fitted v1 model (`price_model.py`) and the decision logic (`bid_rules.py`), copied
  unchanged from the model repo (`invisible-hand-model_GROUP2`, `ml/v1/`). See `model/INTEGRATION.md`.
  No fitting code lives in this repo.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste DATABASE_URL into .env (never commit .env)
python app.py
```

Open http://localhost:5000. On a Mac, if port 5000 is taken (AirPlay Receiver), run `PORT=5050 python app.py`.
Without `DATABASE_URL` the model still works; only the database sample is skipped.

Check the model from a second terminal:

```sh
curl -s -X POST http://localhost:5000/api/predict -H "Content-Type: application/json" \
  -d '{"last_price": 1250, "quantity": 10, "n_approved_sources": 2, "landed_cost": 1000}'
```

Expected: predicted price 1249.66, BID at 1212.17.

## Railway

Railway builds the `Dockerfile` at the repo root (service Settings: Root Directory empty). Set the variable
`DATABASE_URL` to `${{Postgres.DATABASE_URL}}`. The container listens on `0.0.0.0` and Railway's `PORT`.
Every push to `main` redeploys.
