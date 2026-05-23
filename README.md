# QuickLink - URL Shortener with Analytics

## What This Project Is

A Bitly-style URL shortener with a click analytics dashboard. Users paste a long URL, get a short link, and can view detailed analytics (clicks over time, referrer breakdown, device/country stats).

**Purpose:** This project doubles as hands-on practice for a classic system design interview question ("Design a URL shortener") — exercising short code generation, redirect performance, click analytics, and read/write trade-offs end-to-end.

---

## Tech Stack

| Layer | Tool | Why |
|-------|------|-----|
| Backend | **Python + FastAPI** | Already familiar with FastAPI, lightweight, async support |
| Frontend | **React** | Standard, widely used, good for dashboards |
| Database | **MongoDB Atlas** | Free tier (M0, 512MB), managed, flexible schema, fast to iterate on |
| Charts | **Chart.js** or **Recharts** | Free, React-compatible charting |
| Deploy Backend | **Railway** | Free $5 credit, easy FastAPI deployment |
| Deploy Frontend | **Vercel** | Free tier, great for React/Next.js |

**Cost: $0** -- all free tiers.

---

## Features to Build

### MVP (Weekends 1-3)
- [ ] Shorten a URL → get a short code (base62 encoded)
- [ ] Redirect: visiting `/{short_code}` redirects to original URL
- [ ] Click logging: every redirect logs referrer, user-agent, timestamp, IP (hashed)
- [ ] List all shortened links with click counts
- [ ] Basic React frontend with input + link list

### Analytics Dashboard (Weekends 4-5)
- [ ] Clicks over time chart (line/bar chart, last 7/30 days)
- [ ] Top referrers breakdown (pie chart)
- [ ] Device breakdown (mobile/desktop/tablet)
- [ ] Country breakdown (from IP geolocation)
- [ ] Individual link detail page with all analytics

### Stretch Goals (if time permits)
- [ ] Custom aliases (`quicklink.io/my-custom-name`)
- [ ] Link expiration (auto-expire after N days)
- [ ] QR code generation for each short link
- [ ] API key auth for programmatic access
- [ ] Rate limiting

---

## API Design

### Endpoints

```
POST   /api/shorten          Create a short link
  Request:  { "url": "https://example.com/very-long-url" }
  Response: { "short_code": "abc123", "short_url": "https://qlink.io/abc123" }

GET    /{short_code}          Redirect to original URL (HTTP 301/302)
  Side effect: logs click event

GET    /api/links             List all shortened links
  Response: [ { "short_code": "abc123", "original_url": "...", "click_count": 42, "created_at": "..." } ]

GET    /api/stats/{code}      Get analytics for a specific link
  Response: {
    "short_code": "abc123",
    "original_url": "https://...",
    "total_clicks": 142,
    "clicks_by_day": [ { "date": "2026-05-23", "count": 15 }, ... ],
    "top_referrers": [ { "referrer": "twitter.com", "count": 58 }, ... ],
    "devices": { "mobile": 62, "desktop": 35, "tablet": 3 },
    "countries": [ { "country": "US", "count": 45 }, ... ]
  }
```

### HTTP Status Codes
- `201` for successful link creation
- `301` or `302` for redirects
- `404` if short code not found
- `422` if invalid URL submitted

---

## Database Schema (MongoDB)

Two collections in the `quicklink` database.

### Collection: `urls`
```json
{
  "_id": "ObjectId(...)",
  "short_code": "abc123",
  "original_url": "https://example.com/very-long-url",
  "click_count": 0,
  "created_at": "2026-05-23T17:30:00Z"
}
```

Indexes:
```js
db.urls.createIndex({ short_code: 1 }, { unique: true })
db.urls.createIndex({ created_at: -1 })
```

### Collection: `clicks`
```json
{
  "_id": "ObjectId(...)",
  "url_id": "ObjectId(...)",       // reference to urls._id
  "short_code": "abc123",           // denormalized for fast lookups
  "clicked_at": "2026-05-23T17:31:42Z",
  "referrer": "https://twitter.com/...",
  "user_agent": "Mozilla/5.0 ...",
  "device_type": "mobile",          // 'mobile' | 'desktop' | 'tablet'
  "country": "US",                  // ISO country code from IP
  "ip_hash": "<sha256-hex>"         // SHA-256 hashed IP, never store raw
}
```

Indexes:
```js
db.clicks.createIndex({ url_id: 1, clicked_at: -1 })
db.clicks.createIndex({ short_code: 1, clicked_at: -1 })
db.clicks.createIndex({ clicked_at: -1 })
```

Notes:
- MongoDB has no foreign keys; `url_id` is an `ObjectId` reference enforced at the application layer.
- `short_code` is denormalized onto `clicks` so analytics aggregations can be done without a `$lookup` join.
- `click_count` on `urls` is updated with an atomic `$inc` on each redirect (or batched async — see scaling notes).

---

## Architecture

```
User visits quicklink.io/abc123
        │
        ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Vercel      │     │   FastAPI     │     │ MongoDB Atlas │
│  (React App)  │────▶│  (Railway)    │────▶│   (M0 free)   │
│               │     │               │     │               │
│  - Shorten    │     │  - /shorten   │     │  - urls       │
│    page       │     │  - /{code}    │     │    collection │
│  - Dashboard  │     │  - /stats     │     │  - clicks     │
│               │     │               │     │    collection │
└──────────────┘     └──────────────┘     └──────────────┘
```

---

## Short Code Generation Strategy

Use **base62 encoding** (a-z, A-Z, 0-9) of an auto-incrementing ID or random bytes:

```python
import string
import random

ALPHABET = string.ascii_letters + string.digits  # 62 chars

def generate_short_code(length=6):
    return ''.join(random.choices(ALPHABET, k=length))
```

- 6 characters = 62^6 = ~56 billion unique codes
- Check for collisions via the unique index on `short_code`; retry on `DuplicateKeyError`
- Alternative: keep a `counters` collection and use `findAndModify` to atomically increment a sequence, then base62-encode it for deterministic, monotonic codes

---

## Project Structure

```
quicklink-url-shortener/
├── README.md                  ← You are here
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            ← FastAPI app entry point
│   │   ├── config.py          ← Settings, env vars, Mongo URI
│   │   ├── database.py        ← MongoDB client (Motor) + index setup
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── shorten.py     ← POST /api/shorten
│   │   │   ├── redirect.py    ← GET /{short_code}
│   │   │   ├── stats.py       ← GET /api/stats/{code}
│   │   │   └── links.py       ← GET /api/links
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── url.py         ← Document models / helpers
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── url.py         ← Pydantic request/response schemas
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── shortener.py   ← Short code generation logic
│   │       ├── click_logger.py ← Click event logging
│   │       └── analytics.py   ← Aggregation pipelines for stats
│   ├── tests/
│   │   └── test_shorten.py
│   ├── pyproject.toml
│   ├── uv.lock
│   └── .env.example
├── frontend/
│   ├── (React app -- create with `npx create-react-app` or `npm create vite`)
│   └── ...
└── .gitignore
```

---

## Build Order (Weekend by Weekend)

### Weekend 1: Core Backend
1. Set up FastAPI project with virtual environment
2. Connect to MongoDB Atlas (create a free M0 cluster, add a DB user, allow your IP) and ensure indexes on `urls.short_code` and `clicks.url_id`
3. Implement `POST /api/shorten` (generate code, store in DB)
4. Implement `GET /{short_code}` (lookup + redirect)
5. Test with curl/Postman

### Weekend 2: Click Tracking
1. Add click logging to the redirect endpoint
2. Parse user-agent for device type
3. Use a free IP geolocation API (e.g., ip-api.com) for country
4. Hash IPs before storing (SHA-256)
5. Implement `GET /api/stats/{code}` with aggregation queries

### Weekend 3: React Frontend
1. Create React app (Vite recommended)
2. Build the shorten page (input + button + result)
3. Build the link list page
4. Connect to backend API

### Weekend 4: Analytics Dashboard
1. Build the analytics detail page for each link
2. Add Chart.js / Recharts for:
   - Clicks over time (bar chart)
   - Top referrers (pie chart)
   - Device breakdown (donut chart)
3. Add country stats

### Weekend 5: Deploy + Polish
1. Deploy backend to Railway
2. Deploy frontend to Vercel
3. Set environment variables
4. Write final README with screenshots
5. Test the full flow end-to-end

---

## Interview Talking Points

When discussing this project in interviews, be ready to answer:

1. **"How do you generate short codes?"** → base62 encoding, collision detection with retry
2. **"How do you handle collisions?"** → Check DB, retry with new random code; or use DB auto-increment + base62
3. **"How would you scale this to 1M req/day?"** → Redis cache for hot URLs, read replicas, async click logging
4. **"Why MongoDB for this?"** → Workload is two simple collections with high write volume on `clicks` and point lookups on `urls.short_code` — no joins required. Flexible schema makes it easy to add analytics fields later, and MongoDB's aggregation pipeline handles the dashboard queries cleanly. Trade-off vs. Postgres: no FK enforcement and no SQL — referential integrity is enforced in the app layer.
5. **"How do you track analytics without slowing redirects?"** → Background task / async logging so redirect returns immediately
6. **"How do you handle expired/deleted links?"** → Soft delete with TTL, return 410 Gone
7. **"Security concerns?"** → Hash IPs, validate URLs, rate limit creation endpoint

---

## Local Development (Makefile)

A `Makefile` at the repo root wraps the common backend commands so you don't have to remember the full `uvicorn` invocation. Run everything from the project root.

| Command | What it does |
|---------|--------------|
| `make help` (or just `make`) | List all available targets |
| `make install` | Install backend dependencies via `uv sync` |
| `make dev` | Run the backend with auto-reload on `127.0.0.1:8000` |
| `make start` | Run the backend without auto-reload |
| `make prod` | Run with 4 workers, bound to `0.0.0.0` (production-style) |
| `make health` | `curl` the `/health` endpoint to verify the server is up |
| `make test` | Run backend tests with `pytest` |
| `make clean` | Remove `__pycache__` and `.pytest_cache` directories |

Host and port are overridable from the CLI:

```bash
make dev PORT=9000
make dev HOST=0.0.0.0 PORT=8080
```

Under the hood the targets use `uv run --project backend ...`, so the project's virtual environment is picked up automatically — no need to `source backend/.venv/bin/activate` first.

Typical first-run flow:

```bash
make install
make dev
# in another terminal
make health
```

---

## Environment Variables Needed

```env
# .env.example
MONGODB_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=quicklink
FRONTEND_URL=http://localhost:3000
BASE_URL=http://localhost:8000
```

For local development you can run MongoDB in Docker instead of Atlas:

```bash
docker run -d --name quicklink-mongo -p 27017:27017 mongo:7
# then in .env:
# MONGODB_URI=mongodb://localhost:27017
```

**Never commit `.env` to git. Only commit `.env.example` with placeholder values.**

---

*Start date: Weekend 1 of project schedule*
*Target completion: 5 weekends*
*Status: Not started*
