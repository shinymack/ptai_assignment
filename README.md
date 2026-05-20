# PrimeTrade Assignment

Backend-first take-home built with FastAPI, PostgreSQL, Redis, and React. JWT authentication with httpOnly cookie-based access and refresh tokens, role-based access control, task CRUD, Redis caching, structured logging, and a clean React frontend.

---

## Stack

| Layer | Tech |
|---|---|
| API | FastAPI 0.115, Python 3.12+ |
| ORM | SQLAlchemy 2.0 (async-compatible models, sync sessions) |
| Database | PostgreSQL via `psycopg` v3 |
| Cache | Redis via `redis-py` |
| Auth | JWT (`PyJWT`) + `passlib[pbkdf2_sha256]`, httpOnly cookies |
| Config | `pydantic-settings` with `.env` |
| Frontend | React 18, Vite, Zustand, Tailwind CSS v4, Sonner |
| Package mgmt | `uv` (server), `bun` (client) |
| Local services | Docker Compose (Postgres + Redis) |
| Deployment | Neon (Postgres) + Upstash (Redis) |

---

## Features

- Register and login with password hashing and JWT auth
- **Access + refresh token pair** stored as `httpOnly; SameSite=strict` cookies - tokens are never visible to JavaScript
- Silent token refresh via axios interceptor - sessions stay alive without user action
- Server-side refresh token revocation on logout (JTI stored in DB)
- Role-based access: `user` and `admin`
- Full task CRUD with per-user ownership enforcement
- Admin-only user listing endpoint
- API versioned under `/api/v1`
- Swagger UI at `/docs`, ReDoc at `/redoc`
- OpenAPI spec exported to `openapi.json`
- Redis caching on task list reads with invalidation on writes/deletes
- Structured JSON request logging with duration tracking
- Bootstrap admin seeding from env vars on startup
- React frontend with dark/light mode toggle (Sonner toasts, Tailwind v4)

---

## Auth Flow

```
1. POST /auth/login  →  server sets access_token cookie (15 min) + refresh_token cookie (7 days)
2. Every API request →  browser sends access_token cookie automatically (httpOnly, JS can't read it)
3. Access token expires →  axios interceptor calls POST /auth/refresh
4.   /auth/refresh   →  server reads refresh_token cookie, validates JTI against DB, sets new access_token cookie
5. POST /auth/logout →  server marks JTI revoked in DB, deletes both cookies via Set-Cookie
```

Cookies are set with:
- `HttpOnly` - not accessible via `document.cookie` or any JS
- `SameSite=Strict` in local dev, `SameSite=None` when `SECURE_COOKIES=true` in production
- `Secure=True` in production (required for `SameSite=None`)

---

## Project Structure

```
primetrade_assignment/
├── server/                    # FastAPI backend
│   ├── app/
│   │   ├── api/               # Route handlers (thin layer, no business logic)
│   │   │   └── endpoints/     # auth.py, tasks.py, users.py
│   │   ├── core/              # Config, security, exceptions, middleware
│   │   ├── db/                # Engine, session factory, base model
│   │   ├── models/            # SQLAlchemy ORM models (user, task, token)
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic layer
│   │   └── tests/             # pytest suite
│   ├── pyproject.toml
│   └── .env.example
├── client/                    # React frontend
│   ├── src/
│   │   ├── api/               # Axios client (withCredentials, refresh interceptor)
│   │   ├── components/        # Shell, TaskForm, TaskList, ThemeToggle
│   │   ├── pages/             # LoginPage, RegisterPage, DashboardPage
│   │   ├── stores/            # Zustand: authStore (user only), themeStore
│   │   └── styles/            # Tailwind v4 design system
│   └── package.json
├── docker-compose.yml
├── openapi.json               # Exported OpenAPI 3.1 spec
├── SCALABILITY.md             # Architecture and scaling notes
└── .gitignore
```

---

## Local Setup

### Option A - Managed services (Neon + Upstash, default)

```bash
# Server
cd server
cp .env.example .env          # fill DATABASE_URL and REDIS_URL from Neon / Upstash dashboards
uv sync --extra dev
uv run uvicorn app.main:app --reload

# Client (new terminal)
cd client
cp .env.example .env          # set VITE_API_BASE_URL=http://localhost:8000
bun install
bun run dev
```

### Option B - Fully local with Docker Compose

```bash
cp server/.env.docker server/.env
docker compose up -d --build
```

---

## Environment Variables

**Server (`server/.env`)**

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (`postgresql+psycopg://...`) |
| `REDIS_URL` | Redis connection string (`redis://...`) |
| `JWT_SECRET` | Secret key for signing JWTs |
| `JWT_EXPIRE_MINUTES` | Access token lifetime in minutes (default: 15) |
| `JWT_REFRESH_EXPIRE_DAYS` | Refresh token lifetime in days (default: 7) |
| `SECURE_COOKIES` | Set to `true` in production (HTTPS only) — default: `false` |
| `CORS_ORIGINS` | Allowed origins. Use a JSON array string, for example `["https://app.vercel.app"]` |
| `BOOTSTRAP_ADMIN_EMAIL` | Seed admin email (created on startup if missing) |
| `BOOTSTRAP_ADMIN_PASSWORD` | Seed admin password |
| `BOOTSTRAP_ADMIN_NAME` | Seed admin display name |

**Client (`client/.env`)**

| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Base URL of the FastAPI server |

---

## API Reference

Full spec: see `openapi.json` or hit `/docs` when the server is running.

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | None | Register - sets auth cookies, returns user |
| POST | `/api/v1/auth/login` | None | Login - sets auth cookies, returns user |
| POST | `/api/v1/auth/refresh` | Cookie | Exchange refresh cookie for new access cookie |
| POST | `/api/v1/auth/logout` | Cookie | Revoke refresh token JTI, delete both cookies |
| GET | `/api/v1/auth/me` | Cookie | Get current user info |
| GET | `/api/v1/tasks` | Cookie | List own tasks (admin sees all) |
| POST | `/api/v1/tasks` | Cookie | Create a task |
| GET | `/api/v1/tasks/{id}` | Cookie | Get a single task (ownership enforced) |
| PUT | `/api/v1/tasks/{id}` | Cookie | Update a task (ownership enforced) |
| DELETE | `/api/v1/tasks/{id}` | Cookie | Delete a task (ownership enforced) |
| GET | `/api/v1/users` | Cookie + Admin | List all users |
| GET | `/api/v1/health` | None | Health check |

---

## Testing

```bash
cd server
uv run pytest -v
```

6 tests covering: register, login, duplicate rejection, full task CRUD, ownership isolation, and admin user listing. Tests use `TestClient` which maintains a cookie jar automatically - no manual `Authorization` headers needed.

---

## Vercel Deployment (Two Projects)

### 1) Deploy backend (`server/`) on Vercel

- Create a new Vercel project.
- Set **Root Directory** to `server`.
- Framework preset: **Other**.
- Keep [server/vercel.json](/home/shinymack/projects/primetrade_assignment/server/vercel.json) as-is.
- Set these environment variables in Vercel:
  - `DATABASE_URL=postgresql+psycopg://...`
  - `REDIS_URL=redis://...`
  - `JWT_SECRET=<32+ character secret>`
  - `JWT_EXPIRE_MINUTES=15`
  - `JWT_REFRESH_EXPIRE_DAYS=7`
  - `SECURE_COOKIES=true`
  - `CORS_ORIGINS=["https://<your-frontend>.vercel.app"]` (JSON array string, not comma-separated text)
  - optional: `BOOTSTRAP_ADMIN_*`

### 2) Deploy frontend (`client/`) on Vercel

- Create a second Vercel project.
- Set **Root Directory** to `client`.
- Set:
  - `VITE_API_BASE_URL=https://<your-backend>.vercel.app/api/v1`

### 3) Post-deploy checks

- `GET https://<backend>.vercel.app/api/v1/health` returns 200.
- Register/login works from deployed frontend.
- In browser devtools, auth cookies are present with `Secure` and expected `SameSite`.
- Task CRUD works after page reload.

---

## Scalability

See [SCALABILITY.md](./SCALABILITY.md) for a full write-up covering horizontal scaling, connection pooling, Redis cache strategy, and a comparison of managed services vs self-hosted Docker.

---

## Frontend

- **Tailwind CSS v4** with a custom brutalist design system (hard borders, zero radius)
- **DM Sans** (body) + **Space Mono** (labels, badges)
- **Sonner** for toast notifications (success and error feedback)
- **Zustand** for auth (user profile only) and theme state
- Dark mode via `.dark` class on `<html>`
- Token handling is fully transparent - cookies are managed by the browser, JS never sees them
