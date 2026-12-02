
import os, secrets, sqlite3, string, time
from collections import defaultdict, deque
from urllib.parse import urlparse
from flask import Flask, g, jsonify, redirect, request

DB = os.getenv("DB_PATH", "urls.db")
ALPHABET = string.ascii_letters + string.digits
RATE_LIMIT, WINDOW = 10, 60  # 10 creations per minute per IP
hits = defaultdict(deque)
cache = {}  # code -> url (swap for Redis in production)

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("CREATE TABLE IF NOT EXISTS links(code TEXT PRIMARY KEY, url TEXT, clicks INT DEFAULT 0, created REAL)")
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


def rate_limited(ip):
    now, q = time.time(), hits[ip]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False


def valid_url(u):
    p = urlparse(u)
    return p.scheme in ("http", "https") and bool(p.netloc)


@app.post("/shorten")
def shorten():
    if rate_limited(request.remote_addr):
        return jsonify(error="Too many requests"), 429
    url = (request.get_json(silent=True) or {}).get("url", "")
    if not valid_url(url):
        return jsonify(error="Provide a valid http(s) url"), 400
    code = "".join(secrets.choice(ALPHABET) for _ in range(7))
    db = get_db()
    db.execute("INSERT INTO links(code,url,created) VALUES(?,?,?)", (code, url, time.time()))
    db.commit()
    return jsonify(code=code, short_url=request.host_url + code), 201


@app.get("/<code>")
def follow(code):
    db = get_db()
    url = cache.get(code)
    if url is None:
        row = db.execute("SELECT url FROM links WHERE code=?", (code,)).fetchone()
        if not row:
            return jsonify(error="Not found"), 404
        url = cache[code] = row["url"]
    db.execute("UPDATE links SET clicks=clicks+1 WHERE code=?", (code,))
    db.commit()
    return redirect(url, 302)


@app.get("/stats/<code>")
def stats(code):
    row = get_db().execute("SELECT * FROM links WHERE code=?", (code,)).fetchone()
    return (jsonify(dict(row)), 200) if row else (jsonify(error="Not found"), 404)
