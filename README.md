# FlowForge — Distributed Workflow Automation Engine

![CI Status](https://github.com/nikhiltiwari673/flowforge/actions/workflows/ci.yml/badge.svg)

FlowForge is a production-oriented, multi-tenant backend platform for defining, scheduling, and executing automated multi-step workflows asynchronously. Built with **FastAPI**, **Celery**, **PostgreSQL**, and **Redis**, it supports manual runs, secret-authenticated webhooks, cron-based schedules, automatic exponential backoff retries, Redis rate limiting, and execution analytics.

---

## Architecture

```mermaid
flowchart LR
    Client["Client / Webhook Caller"] --> API["FastAPI Service"]
    API -->|Rate Limit 10 req/min| Redis[("Redis Broker & Rate Limiter")]
    API -->|CRUD, Runs, Analytics| PG[("PostgreSQL 17")]
    API -->|Enqueue Task| Redis
    Beat["Celery Beat (60s tick)"] -->|FOR UPDATE SKIP LOCKED| PG
    Beat -->|Dispatch Due Runs| Redis
    Redis --> Worker["Celery Workers"]
    Worker -->|Execute Steps + Backoff Retries| External["External HTTP APIs"]
    Worker -->|Persist Logs & Status| PG
```

---

## Core Features

- **Multi-Tenant Authentication:** JWT-based user registration, login, and strict `owner_id` isolation across workflows, runs, retries, and analytics.
- **Multi-Step Execution Engine:** Asynchronous step runner supporting `log`, `delay`, and `http_request` steps with live log persistence.
- **3 Trigger Modes:**
  - **Manual:** On-demand workflow execution via authenticated REST API.
  - **Webhooks:** External `POST` triggers authenticated via constant-time `X-Webhook-Secret` verification (`secrets.compare_digest`) with secret rotation.
  - **Cron Schedules:** 5-field cron validation (`croniter`) dispatched by Celery Beat using PostgreSQL `FOR UPDATE SKIP LOCKED` to prevent duplicate execution across concurrent schedulers.
- **Reliability & Replay:** Configurable `max_retries` (0–5) with exponential backoff ($2^{\text{attempt}}$ seconds), attempt tracking, trigger payload snapshots, and one-click manual replay for failed runs.
- **Redis Fixed-Window Rate Limiting:** Protects webhook and manual trigger endpoints (10 requests / 60s per workflow) with `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `429 Too Many Requests` (`Retry-After`) headers.
- **Observability & Analytics:** Real-time tenant-scoped summary API computing active/scheduled workflow counts, run breakdown, success rate, and PostgreSQL-computed average run duration.
- **Containerized & CI-Tested:** Single-command 5-service Docker Compose stack (`api`, `worker`, `beat`, `postgres`, `redis`) and GitHub Actions CI running Alembic migrations + 22 automated Pytest integration tests on every push.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **API Framework** | FastAPI, Pydantic v2, Uvicorn |
| **Async Task Queue & Scheduler** | Celery 5, Celery Beat, Croniter |
| **Database & Migrations** | PostgreSQL 17, SQLAlchemy 2, Alembic |
| **Broker & Rate Limiting** | Redis 7 |
| **HTTP Execution & Testing** | HTTPX, Pytest |
| **Containerization & CI** | Docker, Docker Compose, GitHub Actions |

---

## Quick Start (Docker Compose)

Run the entire 5-service stack with a single command from the project root:

```bash
docker compose up --build
```

- **Swagger API Docs:** `http://127.0.0.1:8000/docs`
- Alembic database migrations run automatically when the `api` container starts.

### Run Automated Tests (22 Tests)

While the containers are running:

```bash
docker compose exec api pytest -v
```

### Stop Services

```bash
docker compose down
```

---

## Key API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Register a new user account |
| `POST` | `/api/v1/auth/login` | Authenticate and obtain JWT bearer token |
| `POST` / `GET` | `/api/v1/workflows` | Create or list user workflows |
| `GET` / `PATCH` / `DELETE` | `/api/v1/workflows/{workflow_id}` | Inspect, update (status/cron/steps), or delete a workflow |
| `POST` | `/api/v1/workflows/{workflow_id}/run` | Manually trigger a workflow run (rate-limited) |
| `GET` | `/api/v1/workflows/{workflow_id}/runs` | List execution history and step logs |
| `POST` | `/api/v1/workflows/{workflow_id}/runs/{run_id}/retry` | Replay a failed run with original trigger payload |
| `POST` | `/api/v1/workflows/{workflow_id}/webhook/rotate` | Rotate the workflow's webhook secret token |
| `POST` | `/api/v1/webhooks/{workflow_id}` | Trigger an active workflow externally via `X-Webhook-Secret` |
| `GET` | `/api/v1/analytics/summary` | Fetch workflow counts, success rate, and average run duration |