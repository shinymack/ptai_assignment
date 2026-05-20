# Scalability Notes

## Current Architecture

```
Client (React/Vite)
       |
   API Gateway / Load Balancer
       |
  FastAPI Workers (uvicorn)
       |
  ┌────┴──────┐
  │           │
Postgres    Redis
(Neon)   (Upstash)
```

The backend is stateless. Every request authenticates via JWT; no session state is held in the process.

---

## How it scales horizontally

**Stateless API workers** - because auth is JWT-based and there is no in-process session store, any number of uvicorn workers or containers can run behind a load balancer without sticky sessions. A `docker-compose scale server=N` or a Kubernetes HorizontalPodAutoscaler handles this out of the box.

**Connection pooling** - SQLAlchemy is configured with `pool_size=5`, `max_overflow=10`, and `pool_pre_ping=True`. Each worker gets its own pool; managed Postgres services (Neon, RDS, Supabase) can be fronted by PgBouncer in transaction mode to cap the actual connections seen by the database.

**Redis cache** - the task-list endpoint writes to Redis with a 60-second TTL and invalidates on mutation. This offloads read-heavy list queries entirely. A Redis Cluster or Sentinel setup supports failover; the cache service degrades gracefully when Redis is unavailable (returns `None`, falls back to DB).

---

## Paths to scale further

| Concern | Approach |
|---|---|
| Read traffic spikes | Add read replicas; route `SELECT` queries to replica via SQLAlchemy `execution_options` |
| Write throughput | Shard by user ID, or move to CockroachDB / PlanetScale which are horizontally sharded by default |
| Background jobs | Move email, notifications, or heavy compute to a task queue (Celery + Redis, or ARQ) |
| Rate limiting | Add middleware backed by Redis `INCR`/`EXPIRE` per-IP or per-user |
| Observability | Add OpenTelemetry tracing; structured JSON logs (already implemented) ship to Loki or Datadog |
| CDN | Static React build behind Cloudflare; API responses can be edge-cached where appropriate |
| Microservices | The current layered structure (api / services / models) maps cleanly to service boundaries if a split is ever needed - auth, tasks, and users are already isolated modules |

---

## Token security: why httpOnly cookies over localStorage

The auth implementation uses `httpOnly; SameSite=Strict` cookies instead of localStorage. This matters at scale because XSS is a much more common attack surface than CSRF.

| Attack | localStorage | httpOnly cookie |
|---|---|---|
| XSS | Fatal - any injected script calls `localStorage.getItem('token')` | No impact - `document.cookie` returns empty string for httpOnly cookies |
| CSRF | No impact - `Authorization: Bearer` must be set manually | Mitigated by `SameSite=Strict` - browser won't send cookie on cross-site requests |

**Access + refresh token pair:**

- **Access token** (15 min) - short-lived, used on every API call. Expiry is short to limit the blast radius of a token leak.
- **Refresh token** (7 days) - long-lived, used only to issue a new access token. The JTI (a UUID) is stored in the `refresh_tokens` table so individual sessions can be revoked server-side without invalidating all sessions.

```
Silent refresh flow (invisible to the user):
  Request → 401 (access token expired)
       ↓
  POST /auth/refresh (browser sends refresh_token cookie automatically)
       ↓
  Server validates JTI against DB (not revoked?)
       ↓
  Set-Cookie: access_token=<new> → retry original request
```

**In production**, set `SECURE_COOKIES=true` so cookies are only transmitted over HTTPS.

---

## Language limitations: why Python is not the right choice at scale


FastAPI with uvicorn is fast for Python, but Python carries fundamental constraints that matter at high scale:

**The GIL (Global Interpreter Lock)** - CPython runs only one thread at a time per process. FastAPI works around this using async I/O (`asyncio`), but CPU-bound work still blocks. Spawning multiple processes (`--workers N`) helps but multiplies memory usage linearly. There is no true shared-memory concurrency model.

**Memory footprint** - a single uvicorn worker with all dependencies loaded sits at roughly 80-120 MB. At 10 workers, that is 1 GB just for the API process before handling a single request. Go binaries typically sit at 10-20 MB with comparable capability.

**Throughput ceiling** - benchmarks consistently show Go HTTP services (using `net/http` or frameworks like Gin/Fiber/Chi) handling 3-5x more requests per second than FastAPI at equivalent concurrency levels, with lower tail latency. At low traffic this does not matter; at high traffic it directly translates to infrastructure cost.

**What Go gives you instead:**

- Goroutines are cheap (2 KB stack vs OS thread) - you can handle tens of thousands of concurrent connections in a single process
- True parallelism across all CPU cores with no GIL
- Compiled binary with no runtime dependency, trivially containerized to a ~10 MB image
- Built-in race detector, `pprof` profiling, and first-class HTTP libraries in the standard library
- Explicit error handling forces you to think about failure paths at every callsite

**Practical migration path** - the current codebase is already structured for this. Each service module (`auth_service`, `task_service`, `user_service`) maps 1:1 to a Go package or microservice. The REST contract is documented in `openapi.json`, so a Go rewrite can be done service by service while keeping the same API surface. The database schema stays unchanged; only the application layer is replaced.

**Honest caveat** - Python is a legitimate choice for prototyping speed. This project was built in Python to demonstrate the architecture concepts quickly. In a production system handling significant traffic, the auth service and task service would be better served by Go (or Rust for even lower latency) once the API contract is stable.

---

## Why Neon + Upstash (not local Docker)

For a submission, managed services eliminate the "works on my machine" problem:

- Neon provides a serverless Postgres branch per environment; zero-downtime schema changes via branching.
- Upstash Redis is pay-per-request, works identically to a self-hosted Redis from the application's perspective.

A local Docker Compose is included (`docker-compose.yml`) for reviewers who prefer self-contained evaluation. Copy `server/.env.docker` to `server/.env` and run `docker compose up -d` to run fully offline with local Postgres and Redis containers.
