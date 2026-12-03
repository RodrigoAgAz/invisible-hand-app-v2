"""Minimal Flask page showing three rows from the existing companies table."""
import os

import psycopg
from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def index():
    database_url = os.environ.get("DATABASE_URL", "")
    if not database_url:
        return render_template("index.html", rows=[], error="Set DATABASE_URL to connect the database."), 503
    database_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    try:
        with psycopg.connect(database_url, connect_timeout=10) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute("SET LOCAL statement_timeout = '5s'")
                cursor.execute(
                    "SELECT cage_code, name, state FROM companies ORDER BY cage_code LIMIT 3"
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        app.logger.exception("Database sample could not be loaded")
        return render_template("index.html", rows=[], error="Could not load the database sample. Check the service logs."), 503
    return render_template("index.html", rows=rows, error=None)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
