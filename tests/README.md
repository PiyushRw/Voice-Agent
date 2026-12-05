Run from the repository root with Python 3.12 and Node.js 22:

```sh
python -m pip install -r requirements.txt pytest playwright
python -m pytest -q tests
npm --prefix frontend ci --no-audit --no-fund
npm --prefix frontend run build
python -m playwright install chromium
python tests/browser_smoke.py
```

The browser smoke serves the production build against a disposable loopback-only SQLite workspace, with no `.env` or live-provider credentials. On a fresh Linux runner use `python -m playwright install --with-deps chromium` to install browser system dependencies too.
