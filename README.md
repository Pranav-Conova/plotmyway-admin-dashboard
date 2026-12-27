# PlotMyWay admin

Our own view of every agency: access, trials, subscriptions, payments and plans. For the people
in `ADMIN_EMAILS` only.

- `api/`: FastAPI. Reads the main app's database directly (`app/models.py` lists what it uses).
- `web/`: React. Served by the API in production.

## Who changes what

| Change | Done by |
| --- | --- |
| Extend a trial, give free access, suspend, review a trial check | Here, in the database |
| Cancel, refund, check with Dodo, add or retire plans, retry a webhook | The main app, asked by a signed request (`app/main_api.py`) |
| `paid_until` | Only ever the main app, from what was paid |

Every change is written to `admin_actions`. The database's tables belong to Itinerary-builder-BE:
add columns there first, then here. The admin refuses to start if a column it needs is missing.

An agency shows as Expired here even while the main app isn't locking anyone out yet
(`ACCESS_ENFORCED=false` there).

## Run it locally

1. Start the main app's Postgres and API (Itinerary-builder-BE), with `ADMIN_API_SECRET` set.
2. Copy `.env.example` to `api/.env`. Set `ADMIN_EMAILS` to your email and the same `ADMIN_API_SECRET`.
3. `cd api && python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"`, then
   `.venv/Scripts/uvicorn app.main:app --port 8001`
4. `cd web && npm install && npm run dev`, then open http://localhost:5174 and enter your email.

Checks: `ruff check . && pytest -q` in `api/`; `npm run lint && npm test && npm run build` in `web/`.

## Deploy (Render)

1. In Google Cloud, add `https://admin.plotmyway.com/api/auth/google/callback` to the OAuth client.
2. Deploy the main app first, with `ADMIN_API_SECRET` set.
3. In Render, create a Blueprint from this repo and fill in the values it asks for.
4. Point `admin.plotmyway.com` at the address Render shows.
