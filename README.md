# The Invisible Hand: app

Single-page app: a React page (built with Vite), a Flask backend, and the team's Postgres database.
The page shows three rows from the `companies` table and runs the group v1 model: enter one DIBBS line,
press the button, and the app predicts the winning unit price and recommends bid or no bid.

- `app.py`: Flask backend. `GET /` serves the page, `GET /api/sample` returns the database sample,
  `POST /api/predict` runs the model.
- `frontend/`: the page, a React app built with Vite (source in `frontend/src/`). `npm run build` writes it to
  `frontend/dist/`, which Flask serves.
- `model/`: the fitted v1 model (`price_model.py`) and the decision logic (`bid_rules.py`), copied
  unchanged from the model repo (`invisible-hand-model_GROUP2`, `ml/v1/`). See `model/INTEGRATION.md`.
  No fitting code lives in this repo.

## Run locally

You need Python 3.11+ and Node.js 20.19+ (or 22.12+). Use two terminals, both starting in the repo root.

Terminal 1, the backend (Flask, port 5000):

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste DATABASE_URL into .env (never commit .env)
python app.py
```

Terminal 2, the frontend (Vite dev server, port 5173):

```sh
cd frontend && npm install && npm run dev
```

Open http://localhost:5173. The page reloads as you edit `frontend/src/`, and Vite passes every `/api` request
to Flask on port 5000. On a Mac, if port 5000 is taken (AirPlay Receiver), run `PORT=5050 python app.py` in
terminal 1 and `FLASK_PORT=5050 npm run dev` in terminal 2. Windows PowerShell 5.1 has no `&&`: run
`cd frontend`, `npm install` and `npm run dev` one at a time.
Without `DATABASE_URL` the model still works; only the database sample is skipped.

To see the page the way Railway serves it, run `npm run build` in `frontend/` and open http://localhost:5000:
Flask serves the build from `frontend/dist/`.

Check the model from another terminal:

```sh
curl -s -X POST http://localhost:5000/api/predict -H "Content-Type: application/json" \
  -d '{"last_price": 1250, "quantity": 10, "n_approved_sources": 2, "landed_cost": 1000}'
```

Expected: predicted price 1249.66, BID at 1212.17.

## Railway

Railway builds the `Dockerfile` at the repo root (service Settings: Root Directory empty) in two stages: Node
builds the React app, then the Python image copies in `frontend/dist/` and runs Flask with gunicorn. Set the variable
`DATABASE_URL` to `${{Postgres.DATABASE_URL}}`. The container listens on `0.0.0.0` and Railway's `PORT`.
Every push to `main` redeploys.
