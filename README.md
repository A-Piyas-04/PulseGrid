# PulseGrid

End-to-end habit tracker split into three FastAPI microservices, fronted by Nginx, with Prometheus + Grafana observability — a compact DevOps portfolio project.

## Architecture

```
client → nginx (:8088) → stats-service → habit-service → user-service
                              ↑              ↑
                         Prometheus scrapes /metrics on all three
                              ↑
                           Grafana
```

| Service | Host port | Role |
|---|---|---|
| nginx | 8088 | API gateway (8080 often busy on Windows) |
| user-service | 8001 | Create / fetch users |
| habit-service | 8002 | Habits + completion; verifies user exists |
| stats-service | 8003 | Aggregated stats per user |
| prometheus | 9090 | Metrics scrape |
| grafana | 3000 | Dashboards (`admin` / `admin`) |

## Quick start

**Prerequisite:** Docker Desktop (or Docker Engine + Compose v2).

```bash
docker compose up --build
```

Optional overrides: copy `.env.example` to `.env`.

## Curl demo (via gateway)

```bash
# 1. Create a user
curl -s -X POST http://localhost:8088/users \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Ada\",\"email\":\"ada@example.com\"}"

# 2. Create a habit for user 1
curl -s -X POST http://localhost:8088/habits \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":1,\"title\":\"Drink water\"}"

# 3. Mark habit 1 complete
curl -s -X POST http://localhost:8088/habits/1/complete

# 4. Fetch stats
curl -s http://localhost:8088/stats/1
```

Expected stats shape: `{"total_habits":1,"total_completions":1,"most_completed":"Drink water"}`.

## Observability

- Metrics: `http://localhost:8001/metrics` (also 8002 / 8003)
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 — provisioned **PulseGrid** dashboard (request rate, p95 latency, 5xx rate)

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs pytest per service and builds each Dockerfile on push/PR.

## Local tests

```bash
cd user-service && pip install -r requirements.txt && pytest -q
cd ../habit-service && pip install -r requirements.txt && pytest -q
cd ../stats-service && pip install -r requirements.txt && pytest -q
```

## Why this project

The app logic is intentionally small. The value is the infrastructure: Compose networking by service name, gateway routing, inter-service HTTP, and a live metrics stack you can explain in an interview.
