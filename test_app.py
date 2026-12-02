import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
import app as m

c = m.app.test_client()


def test_shorten_redirect_stats():
    r = c.post("/shorten", json={"url": "https://example.com"})
    code = r.get_json()["code"]
    assert c.get(f"/{code}").status_code == 302
    assert c.get(f"/stats/{code}").get_json()["clicks"] == 1


def test_invalid_url():
    assert c.post("/shorten", json={"url": "nope"}).status_code == 400


def test_rate_limit():
    m.hits.clear()
    codes = [c.post("/shorten", json={"url": "https://a.com"}).status_code for _ in range(12)]
    assert codes.count(429) == 2
