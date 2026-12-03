"""The Invisible Hand: Flask backend for the single-page app with the group v1 model.

Routes:
  GET  /             the page: the React app built by Vite into frontend/dist/ (source in frontend/src/)
  GET  /api/sample   three rows from the companies table (needs DATABASE_URL)
  POST /api/predict  one DIBBS line -> predicted winning unit price + bid / no-bid decision

The fitted model and the decision logic live in model/ (copied from the model repo; see
model/INTEGRATION.md). No fitting or evaluation code here.
"""
import os

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from model.bid_rules import decide
from model.price_model import predict_price

load_dotenv()  # reads DATABASE_URL from .env when running locally; Railway sets it as a variable

# `npm run build` in frontend/ writes the React app to frontend/dist/; Flask serves it from there.
app = Flask(__name__, static_folder="frontend/dist", static_url_path="")


@app.get("/")
def index():
    if not os.path.isfile(os.path.join(app.static_folder, "index.html")):
        return (
            "Frontend not built. In development, open the Vite dev server (cd frontend, npm run dev) "
            "at http://localhost:5173; or run npm run build in frontend/ and reload this page.",
            404,
        )
    return app.send_static_file("index.html")


@app.get("/api/sample")
def sample():
    database_url = os.environ.get("DATABASE_URL", "")
    if not database_url:
        return jsonify(rows=[], error="Database sample not shown: DATABASE_URL is not set."), 503
    database_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    try:
        with psycopg.connect(database_url, connect_timeout=10) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute("SET LOCAL statement_timeout = '5s'")
                cursor.execute("SELECT cage_code, name, state FROM companies ORDER BY cage_code LIMIT 3")
                rows = [{"cage_code": c, "name": n, "state": s} for c, n, s in cursor.fetchall()]
    except psycopg.Error:
        app.logger.exception("Database sample could not be loaded")
        return jsonify(rows=[], error="Could not load the database sample. Check the service logs."), 503
    return jsonify(rows=rows, error=None)


@app.post("/api/predict")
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
