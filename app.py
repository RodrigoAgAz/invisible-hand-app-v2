"""The Invisible Hand: Flask backend for the single-page app with the group v2 model.

Routes:
  GET  /             the page: the React app built by Vite into frontend/dist/ (source in frontend/src/)
  POST /api/predict  {nsn, quantity, landed_cost} -> predicted price, 80% range, recommended bid, P(win),
                     expected profit, BID / NO BID, last 5 awards
  GET  /api/winprob  ?nsn=...&quantity=... -> P(win) at 25 bids across the 80% range (for the chart)

The NSN's award history is read from the database (DATABASE_URL, read-only). The fitted model and the decision
logic live in model/ (copied from the model repo). No fitting or evaluation code here.
"""
import math
import os
from datetime import date
from statistics import median

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from model.bid_rules import decide
from model.price_model import adjusted_last_price, predict_log_price, price_range_80, win_probability

load_dotenv()  # reads DATABASE_URL from .env when running locally; Railway sets it as a variable

app = Flask(__name__, static_folder="frontend/dist", static_url_path="")

# One query: the NSN's award history with the same price filter the model was trained with (verified sources,
# plus derived prices within 5x of the verified median), and an award listed twice (modification suffix) once.
HISTORY_SQL = """
WITH h AS (
  SELECT award_date, unit_price, quantity, source,
         CASE WHEN upper(contract_number) ~ '^.{13}P[0-9]{5}$' THEN left(upper(contract_number), 13)
              ELSE upper(coalesce(contract_number, '')) END AS contract
  FROM award_history
  WHERE nsn = %(nsn)s AND source <> 'synthetic' AND unit_price > 0 AND quantity > 0 AND award_date < %(today)s
), med AS (
  SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY unit_price) AS m
  FROM h WHERE source IN ('rfq_pdf_history', 'award_pdf')
)
SELECT DISTINCT award_date, unit_price, quantity, contract
FROM h CROSS JOIN med
WHERE source IN ('rfq_pdf_history', 'award_pdf') OR unit_price BETWEEN m / 5 AND m * 5
ORDER BY award_date DESC, contract
"""


@app.get("/")
def index():
    if not os.path.isfile(os.path.join(app.static_folder, "index.html")):
        return "Frontend not built: run npm run build in frontend/ and reload this page.", 404
    return app.send_static_file("index.html")


def award_history(nsn, today):
    url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(url, connect_timeout=10, options="-c default_transaction_read_only=on") as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '5s'")
            cur.execute(HISTORY_SQL, {"nsn": nsn, "today": today})
            return [(d, float(p), float(q), c) for d, p, q, c in cur.fetchall()]


def line_inputs(data):
    """Check the line, look up its history and predict. Returns (line, None) or (None, error response)."""
    try:
        nsn = str(data["nsn"]).replace("-", "").strip()
        quantity = float(data["quantity"])
        aso = str(data.get("approved_source_only", False)).lower() in ("true", "1")
        n_sources = int(data.get("n_approved_sources", 1))
        if len(nsn) != 13 or not nsn.isdigit() or quantity <= 0 or n_sources < 0:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return None, (jsonify(error="Enter a 13-digit NSN and a quantity above 0."), 400)
    today = date.today()
    try:
        history = award_history(nsn, today)
    except (KeyError, psycopg.Error):
        app.logger.exception("Award history could not be loaded")
        return None, (jsonify(error="Could not read the award history. Check the service logs."), 503)
    if not history:
        return None, (jsonify(error="No price history for this NSN: get a supplier quote first.", nsn=nsn), 404)
    last_date = history[0][0]
    last_price = median(p for d, p, _, _ in history if d == last_date)  # same-day awards: their median
    pred = predict_log_price(adjusted_last_price(last_price, nsn[:4], last_date, today), quantity, aso, n_sources)
    return {"nsn": nsn, "quantity": quantity, "pred": pred, "last_price": last_price, "last_date": last_date,
            "history": history}, None


@app.post("/api/predict")
def predict():
    data = request.get_json(silent=True) or {}
    try:
        landed_cost = float(data["landed_cost"])
        if landed_cost <= 0:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Enter a landed cost per unit above 0."), 400
    line, err = line_inputs(data)
    if err:
        return err
    d = decide(line["pred"], landed_cost)
    low, high = price_range_80(line["pred"])
    ep = d["expected_profit_per_unit"]
    return jsonify(
        nsn=line["nsn"], predicted_price=round(math.exp(line["pred"]), 2), range_80=[round(low, 2), round(high, 2)],
        last_award_price=round(line["last_price"], 2), last_award_date=line["last_date"].isoformat(),
        prior_awards=len(line["history"]), **d,
        expected_profit_line=round(ep * line["quantity"], 2) if ep is not None else None,
        last_5_awards=[{"date": a.isoformat(), "unit_price": p, "quantity": q, "contract": c}
                       for a, p, q, c in line["history"][:5]],
    )


@app.get("/api/winprob")
def winprob():
    line, err = line_inputs(request.args)
    if err:
        return err
    low, high = price_range_80(line["pred"])
    bids = [low + (high - low) * i / 24 for i in range(25)]
    return jsonify(nsn=line["nsn"], points=[{"bid": round(b, 2), "p_win": round(win_probability(b, line["pred"]), 4)}
                                            for b in bids])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
