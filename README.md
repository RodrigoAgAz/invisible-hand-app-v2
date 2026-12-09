# The Invisible Hand: app

Single-page app: a React page (built with Vite), a Flask backend, and the DIBBS award history in Postgres.
Enter an NSN, quantity and landed cost; the app looks up the NSN's past awards (read-only), predicts the winning
unit price with an 80% range, and recommends the bid that maximises expected profit (BID / NO BID), with a
win-probability curve and the last 5 awards.

Model v2 (tag `v2`): fitted on real DIBBS awards with a time-ordered split. Each line gets a part type (how much
its price has moved x how old its last award is x this order's size against the last one); a table of past price
moves for that type gives the predicted price, the 80% range and P(win); the bid maximises expected profit. NO BID
if the latest RFQ for the NSN is approved-source-only and you have not ticked that you can supply an approved
source's part, or if the line is expected to make under $50. v1 (tag `v1`): synthetic data, kept for
comparison in the model repo.

Full technical specification: `ml/v2/SPEC.md` in the model repo (`invisible-hand-model-v2`).

- `app.py`: Flask backend. `GET /` serves the page, `POST /api/predict` runs the model,
  `GET /api/winprob` returns the points of the win-probability curve.
- `frontend/`: the page, a React app built with Vite (source in `frontend/src/`). `npm run build` writes it to
  `frontend/dist/`, which Flask serves.
- `model/`: the fitted v2 model (`price_model.py`) and the decision logic (`bid_rules.py`), copied
  unchanged from the model repo (`invisible-hand-model_GROUP2`, `ml/v2/`). See `model/INTEGRATION.md`.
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
`DATABASE_URL` must point to a database with the `award_history` table; the app only reads it.

To see the page the way Railway serves it, run `npm run build` in `frontend/` and open http://localhost:5000:
Flask serves the build from `frontend/dist/`.

Check the model from another terminal:

```sh
curl -s -X POST http://localhost:5000/api/predict -H "Content-Type: application/json" \
  -d '{"nsn": "2530014705919", "quantity": 10, "landed_cost": 300}'
curl -s "http://localhost:5000/api/winprob?nsn=2530014705919&quantity=10"
```

An NSN with no award history returns "No price history for this NSN: get a supplier quote first."

## Railway

Railway builds the `Dockerfile` at the repo root (service Settings: Root Directory empty) in two stages: Node
builds the React app, then the Python image copies in `frontend/dist/` and runs Flask with gunicorn. Set the variable
`DATABASE_URL` to `${{Postgres.DATABASE_URL}}` (the Postgres service that holds `award_history`). The container listens on `0.0.0.0` and Railway's `PORT`.
Every push to `main` redeploys.
