"""The Invisible Hand: minimal Flask page with the group v1 model.

The page shows three rows from the companies table (when DATABASE_URL is set) and a form: enter a DIBBS
line, press the button, and the v1 model predicts the winning unit price and recommends bid / no bid.
Only the fitted model (model_v1.json, from the model repo's ml/v1/fit_v1.py) and the decision logic live here.
"""
import json
import math
import os
from pathlib import Path

import psycopg
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

MODEL = json.loads((Path(__file__).with_name("model_v1.json")).read_text())
BID_SHADE = 0.97      # bid 3% under the predicted winning price
MIN_MARGIN = 0.05     # never bid below landed cost + 5% (same rule as the team backtest)


def predict_price(last_price: float, quantity: float, approved_source_only: bool, n_sources: int) -> float:
    x = {
        "log_last_price": math.log(last_price),
        "log_quantity": math.log(quantity),
        "approved_source_only": 1.0 if approved_source_only else 0.0,
        "n_approved_sources": float(n_sources),
    }
    log_p = MODEL["intercept"] + sum(MODEL["coefficients"][f] * x[f] for f in MODEL["features"])
    return math.exp(log_p)


def decide(predicted_price: float, landed_cost: float) -> dict:
    bid = round(predicted_price * BID_SHADE, 2)
    floor = round(landed_cost * (1 + MIN_MARGIN), 2)
    ok = bid >= floor
    return {
        "decision": "BID" if ok else "NO BID",
        "recommended_bid": bid if ok else None,
        "floor": floor,
        "margin_per_unit": round(bid - landed_cost, 2) if ok else None,
    }


def db_sample():
    database_url = os.environ.get("DATABASE_URL", "")
    if not database_url:
        return [], "Database sample not shown: DATABASE_URL is not set."
    database_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    try:
        with psycopg.connect(database_url, connect_timeout=10) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute("SET LOCAL statement_timeout = '5s'")
                cursor.execute("SELECT cage_code, name, state FROM companies ORDER BY cage_code LIMIT 3")
                return cursor.fetchall(), None
    except psycopg.Error:
        app.logger.exception("Database sample could not be loaded")
        return [], "Could not load the database sample. Check the service logs."


@app.get("/")
def index():
    rows, error = db_sample()
    return render_template("index.html", rows=rows, error=error, model=MODEL)


@app.post("/predict")
def predict():
    data = request.get_json(silent=True) or {}
    try:
        last_price = float(data["last_price"])
        quantity = float(data["quantity"])
        landed_cost = float(data["landed_cost"])
        n_sources = int(data.get("n_approved_sources", 1))
        approved_only = bool(data.get("approved_source_only", False))
        if last_price <= 0 or quantity <= 0 or landed_cost < 0 or n_sources < 0:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Enter a positive last award price and quantity, and a landed cost of 0 or more."), 400
    price = predict_price(last_price, quantity, approved_only, n_sources)
    return jsonify(predicted_price=round(price, 2), **decide(price, landed_cost))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
