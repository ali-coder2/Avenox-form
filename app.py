"""Avenox bekleme listesi: index.html'i sunar, e-postaları SQLite'a kaydeder.

Kurulum:  pip install flask
Çalıştır: python app.py   (http://localhost:5000)
Listeyi gör: sqlite3 waitlist.db "select * from waitlist"
"""
import re
import sqlite3
import time
from collections import defaultdict
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)
DB = "waitlist.db"
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
hits = defaultdict(list)  # basit IP başına hız sınırı


def db():
    con = sqlite3.connect(DB)
    con.execute(
        "create table if not exists waitlist ("
        "email text primary key, bots text, created_at integer)"
    )
    return con


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.post("/api/waitlist")
def join():
    data = request.get_json(silent=True) or {}
    if data.get("website"):  # bal küpü alanı: botlar doldurur
        return jsonify(ok=True)

    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    now = time.time()
    hits[ip] = [t for t in hits[ip] if now - t < 3600]
    if len(hits[ip]) >= 5:
        return jsonify(error="too_many"), 429
    hits[ip].append(now)

    email = str(data.get("email", "")).strip().lower()[:254]
    if not EMAIL_RE.match(email):
        return jsonify(error="invalid_email"), 400

    con = db()
    con.execute(
        "insert or ignore into waitlist values (?,?,?)",
        (email, str(data.get("bots", ""))[:30], int(now)),
    )
    con.commit()
    con.close()
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
  
