# URL Shortener (Flask)
Short links, click counts, per-IP rate limiting, in-memory cache.
```bash
pip install -r requirements.txt
flask --app app run
curl -X POST localhost:5000/shorten -H "Content-Type: application/json" -d '{"url":"https://example.com"}'
pytest
```
Next steps: replace `cache` and `hits` with Redis, add custom aliases and expiry dates.
