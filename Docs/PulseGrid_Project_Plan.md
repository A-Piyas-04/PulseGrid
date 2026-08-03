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

| Service | Port | Responsibility | Depends on |
|---|---|---|---|
| user-service | 8001 | Create / fetch users | — |
| habit-service | 8002 | Create habits, mark complete; verifies user via user-service | user-service |
| stats-service | 8003 | Aggregate stats per user | habit-service |
| nginx | 8080 | API gateway / reverse proxy — routes /users, /habits, /stats | all 3 above |
| prometheus | 9090 | Scrapes /metrics from all 3 services | — |
| grafana | 3000 | Dashboards on top of Prometheus | prometheus |

All 6 containers sit on one Docker Compose network. Services call each other by container name (e.g. `http://user-service:8000/users/1`), not localhost — this is the core Docker networking concept the project teaches.

---

## 3. Repository Structure

```
pulsegrid/
├── user-service/
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── habit-service/
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── stats-service/
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── nginx/
│   └── nginx.conf
├── prometheus/
│   └── prometheus.yml
├── grafana/
│   └── dashboards/pulsegrid.json
├── .github/workflows/ci.yml
├── docker-compose.yml
└── README.md
```

---

## 4. API Specification

### user-service
- `POST /users` — body: `{name, email}` → returns `{id, name, email}`
- `GET /users/{id}` → returns user or 404

### habit-service
- `POST /habits` — body: `{user_id, title}` → calls `GET user-service/users/{user_id}` first; 404 if user doesn't exist
- `GET /habits/{user_id}` → list all habits for a user
- `POST /habits/{id}/complete` → increments completion count, stores timestamp

### stats-service
- `GET /stats/{user_id}` → calls `GET habit-service/habits/{user_id}`, returns `{total_habits, total_completions, most_completed}`

Storage: SQLite (one file per service) or in-memory dict — either is fine, the project doesn't test on data durability.

---

## 5. Step-by-Step Build Plan

### Phase 1 — Scaffolding (30 min)
- Create the repo folder structure shown above.
- In Cursor, generate a minimal FastAPI skeleton for each of the 3 services (just the app object + one health check route each) to confirm they run individually with `uvicorn` first.
- Write a one-line `Dockerfile` for each service (same pattern, just different app names) — python:3.11-slim base, copy, pip install, uvicorn CMD.

### Phase 2 — Service logic (60–90 min)
- Build user-service endpoints first (no dependencies on anything else).
- Build habit-service endpoints, including the outbound HTTP call to user-service using `httpx`. Test this call works locally before moving on — this is the trickiest part of the whole project.
- Build stats-service endpoint, calling habit-service the same way.
- Test the full chain manually with curl: create a user, create a habit for them, mark it complete, fetch stats.

### Phase 3 — Containerize (30–45 min)
- Write `docker-compose.yml` defining all 3 FastAPI services on a shared network, each with its own port mapping.
- Replace any `localhost` references in the inter-service calls with the Docker Compose service name (e.g. `user-service`).
- Run `docker compose up --build` and re-test the full chain through the exposed ports.

### Phase 4 — Nginx gateway (20–30 min)
- Add an `nginx` service to compose, mount `nginx.conf`.
- Configure location blocks: `/users/` → user-service, `/habits/` → habit-service, `/stats/` → stats-service.
- Re-test everything through nginx's single port (8080) instead of hitting services directly.

### Phase 5 — Observability (45–60 min)
- `pip install prometheus-fastapi-instrumentator` in all 3 services; add the 3-line instrumentation snippet to each — exposes `/metrics` automatically.
- Add `prometheus` service to compose with a `prometheus.yml` scrape config listing all 3 service targets.
- Add `grafana` service to compose. Log in, add Prometheus as a data source, import a public FastAPI dashboard JSON (search grafana.com dashboards for "FastAPI").
- Generate some traffic (curl loop) and confirm the dashboard updates live — per-service request rate, latency, error rate panels.

### Phase 6 — CI pipeline (20–30 min)
- Add `.github/workflows/ci.yml`: on push, spin up a matrix job per service that installs deps and runs a basic test file (even 2–3 pytest smoke tests per service is enough).
- Optional stretch: add a build step that builds each Docker image to confirm the Dockerfiles are valid.

### Phase 7 — Polish (20 min)
- Write a README with the architecture diagram, setup instructions (`docker compose up`), and a short project rationale.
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

## 7. CV Bullet Point

**PulseGrid** | Docker, FastAPI, Nginx, Prometheus, Grafana, GitHub Actions | GitHub

- Built a 3-service microservices system (user, habit, stats) with inter-service HTTP calls, an Nginx API gateway, and Docker Compose orchestration.
- Instrumented all services with Prometheus metrics and built Grafana dashboards to monitor per-service request rate, latency, and error rate in real time.

---

## 8. Likely AI Interview Questions on This Project

- Why did you split this into 3 separate services instead of one app?
- What happens if user-service goes down while habit-service is running — how does your system behave?
- Why put Nginx in front of the services instead of exposing them directly?
- What does Prometheus actually do, and how is it different from what Grafana does?
- How do the containers find each other by name inside Docker Compose?
- If this had to scale to 10x traffic, what's the first thing you'd change?
- What would you add if you had another week? (retry logic, circuit breaker on the inter-service call, persistent DB instead of SQLite/in-memory, auth)

---

*Plan generated for PulseGrid — a scoped, honest, intern-level DevOps project. Every line here should be something you can explain in your own words in the interview.*
