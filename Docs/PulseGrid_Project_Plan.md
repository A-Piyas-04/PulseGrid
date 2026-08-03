# PulseGrid

*End-to-End Build Plan | 3-Service Microservices Habit Tracker with Full Observability*

---

## 1. Project Overview

PulseGrid is a minimal habit-tracking system deliberately split into three independent microservices to practice real DevOps skills: container orchestration, inter-service communication, API gateway routing, and full-stack observability. The application logic itself is intentionally simple — the goal is the infrastructure around it, not the feature set.

**Target build time:** 3–5 hours (one sitting)

**Purpose on CV:** Demonstrates Docker Compose, Nginx, Prometheus, Grafana, GitHub Actions CI, and microservice-to-microservice HTTP calls.

---

## 2. Architecture

**Service dependency chain:**

```
client → nginx (gateway) → stats-service → habit-service → user-service
```

**Services:**

| Service | Host port | Container port | Responsibility | Depends on |
|---|---|---|---|---|
| user-service | 8001 | 8000 | Create / fetch users | — |
| habit-service | 8002 | 8000 | Create habits, mark complete; verifies user via user-service | user-service |
| stats-service | 8003 | 8000 | Aggregate stats per user | habit-service |
| nginx | 8080 | 80 | API gateway / reverse proxy — routes /users, /habits, /stats | all 3 above |
| prometheus | 9090 | 9090 | Scrapes /metrics from all 3 services | — |
| grafana | 3000 | 3000 | Dashboards on top of Prometheus | prometheus |

All 6 containers sit on one Docker Compose network. Services call each other by container name (e.g. `http://user-service:8000/users/1`), not localhost — this is the core Docker networking concept the project teaches.

---

## 3. Repository Structure

```
pulsegrid/
├── .github/
│   └── workflows/
│       └── ci.yml                 # GitHub Actions: lint/test + optional image build
├── Docs/
│   └── PulseGrid_Project_Plan.md  # This plan
├── user-service/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py                # FastAPI routes + Prometheus instrumentator
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_main.py           # Smoke / unit tests for CI
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── habit-service/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── stats-service/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── nginx/
│   └── nginx.conf                 # Reverse-proxy location blocks
├── prometheus/
│   └── prometheus.yml             # Scrape configs for the 3 services
├── grafana/
│   ├── provisioning/
│   │   ├── datasources/
│   │   │   └── datasource.yml     # Auto-wire Prometheus (no manual UI setup)
│   │   └── dashboards/
│   │       └── dashboards.yml     # Tell Grafana where to load JSON dashboards
│   └── dashboards/
│       └── pulsegrid.json         # Pre-built FastAPI / request metrics dashboard
├── .env.example                   # Documented env vars (copy → .env if overriding)
├── .gitignore                     # .env, __pycache__, .venv, SQLite files, IDE junk
├── docker-compose.yml             # All 6 services + shared network
└── README.md                      # Architecture, quickstart, curl demo
```

**Files intentionally omitted (not needed for this scope):**
- Root `Dockerfile` — each service has its own
- Kubernetes / Helm — Compose-only project
- Redis / Postgres — SQLite or in-memory dict is enough
- TLS / secrets manager — local demo only
- `Makefile` — optional nicety; `docker compose` is sufficient

**Env vars (via `.env` / `.env.example`, all optional with sensible defaults):**

| Variable | Default | Used by |
|---|---|---|
| `USER_SERVICE_URL` | `http://user-service:8000` | habit-service |
| `HABIT_SERVICE_URL` | `http://habit-service:8000` | stats-service |
| `GF_SECURITY_ADMIN_USER` | `admin` | grafana |
| `GF_SECURITY_ADMIN_PASSWORD` | `admin` | grafana |
| `GF_USERS_ALLOW_SIGN_UP` | `false` | grafana |

A committed `.env` is **not** required — Compose defaults cover local runs. `.env.example` exists so overrides are documented; `.gitignore` excludes `.env` if you create one.

---

## 4. API Specification

### user-service
- `POST /users` — body: `{name, email}` → returns `{id, name, email}`
- `GET /users/{id}` → returns user or 404
- `GET /health` — liveness
- `GET /metrics` — Prometheus scrape target

### habit-service
- `POST /habits` — body: `{user_id, title}` → calls `GET user-service/users/{user_id}` first; 404 if user doesn't exist
- `GET /habits/{user_id}` → list all habits for a user
- `POST /habits/{id}/complete` → increments completion count, stores timestamp
- `GET /health` — liveness
- `GET /metrics` — Prometheus scrape target

### stats-service
- `GET /stats/{user_id}` → calls `GET habit-service/habits/{user_id}`, returns `{total_habits, total_completions, most_completed}`
- `GET /health` — liveness
- `GET /metrics` — Prometheus scrape target

Storage: SQLite (one file per service) or in-memory dict — either is fine, the project doesn't test on data durability.

---

## 5. Step-by-Step Build Plan

### Phase 1 — Scaffolding (30 min)
- Create the repo folder structure shown above.
- Generate a minimal FastAPI skeleton for each of the 3 services (app object + health check) to confirm they run individually with `uvicorn` first.
- Write a Dockerfile for each service (same pattern, different app names) — `python:3.11-slim` base, copy, pip install, uvicorn CMD.
- Add `.gitignore`, `.dockerignore` per service, and `.env.example`.

### Phase 2 — Service logic (60–90 min)
- Build user-service endpoints first (no dependencies on anything else).
- Build habit-service endpoints, including the outbound HTTP call to user-service using `httpx`. Test this call works locally before moving on — this is the trickiest part of the whole project.
- Build stats-service endpoint, calling habit-service the same way.
- Test the full chain manually with curl: create a user, create a habit for them, mark it complete, fetch stats.

### Phase 3 — Containerize (30–45 min)
- Write `docker-compose.yml` defining all 3 FastAPI services on a shared network, each with host→container port mapping (`8001:8000`, etc.).
- Use env-driven service URLs (Compose service names), not `localhost`.
- Run `docker compose up --build` and re-test the full chain through the exposed ports.

### Phase 4 — Nginx gateway (20–30 min)
- Add an `nginx` service to compose, mount `nginx.conf`.
- Configure location blocks: `/users/` → user-service, `/habits/` → habit-service, `/stats/` → stats-service.
- Re-test everything through nginx's single port (8080) instead of hitting services directly.

### Phase 5 — Observability (45–60 min)
- `pip install prometheus-fastapi-instrumentator` in all 3 services; instrument each app — exposes `/metrics` automatically.
- Add `prometheus` service to compose with a `prometheus.yml` scrape config listing all 3 service targets (container port `8000`).
- Add `grafana` service with **provisioned** datasource + dashboard JSON so login is `admin`/`admin` and the dashboard appears with no manual UI setup.
- Generate some traffic (curl loop) and confirm the dashboard updates live — per-service request rate, latency, error rate panels.

### Phase 6 — CI pipeline (20–30 min)
- Add `.github/workflows/ci.yml`: on push, matrix job per service that installs deps and runs pytest smoke tests.
- Optional stretch: add a build step that builds each Docker image to confirm the Dockerfiles are valid.

### Phase 7 — Polish (20 min)
- Write a README with the architecture diagram, setup instructions (`docker compose up`), curl demo, and short project rationale.
- Take a screenshot of the live Grafana dashboard — useful for a portfolio site or LinkedIn post, not just the CV line.

---

## 6. Key Config Snippets

**prometheus.yml**

```yaml
global:
  scrape_interval: 5s

scrape_configs:
  - job_name: 'user-service'
    static_configs:
      - targets: ['user-service:8000']
  - job_name: 'habit-service'
    static_configs:
      - targets: ['habit-service:8000']
  - job_name: 'stats-service'
    static_configs:
      - targets: ['stats-service:8000']
```

**nginx.conf** (gateway routing, simplified)

```nginx
location /users/ {
    proxy_pass http://user-service:8000/users/;
}
location /habits/ {
    proxy_pass http://habit-service:8000/habits/;
}
location /stats/ {
    proxy_pass http://stats-service:8000/stats/;
}
```

**FastAPI instrumentation** (add to each service's main.py)

```python
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()
Instrumentator().instrument(app).expose(app)
```

---

## 7. Prerequisites (what you need installed)

| Tool | Required? | Why |
|---|---|---|
| Docker Desktop (or Docker Engine + Compose v2) | **Yes** | Runs all 6 containers |
| Git | Yes | Version control / push for CI |
| GitHub remote | Only for CI | Actions run after you push |
| Local Python 3.11+ | Optional | Handy for editing/tests outside containers; not required if you only use Compose |
| Cloud accounts / API keys / paid services | **No** | Fully local stack |

---

*Plan generated for PulseGrid — a scoped, honest, intern-level DevOps project. Every line here should be something you can explain in your own words in the interview.*
