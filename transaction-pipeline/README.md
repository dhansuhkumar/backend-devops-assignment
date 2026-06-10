# AI-Powered Transaction Processing Pipeline

A production-quality, fully containerised backend API for asynchronous financial transaction processing with LLM-powered classification and anomaly detection.

---

## Architecture

![Architecture Diagram](architecture.png)

*Draw.io public link:* [View Interactive Diagram](https://viewer.diagrams.net/?tags=%7B%7D&lightbox=1&highlight=0000FF&edit=_blank&layers=1&nav=1&title=Architecture%20Diagram.png&dark=auto#R%3Cmxfile%3E%3Cdiagram%20name%3D%22Page-1%22%20id%3D%2287olRis12DOKbmSdc13v%22%3E7Zpbd9o4EMc%2FDeckD%2BHYko3tx0DIZU%2FSpCHddp%2F2KLYAbYxEZTmBfvod%2BQK%2BkC4h5rJNeUjssWQs%2FX%2BaGY1p4d5kdiHJdHwjAhq2kBHMWvishZDpmA7805Z5ajlxUGoYSRZkjZaGAftBM6ORWWMW0KjUUAkRKjYtG33BOfVVyUakFC%2FlZkMRlr91Ska0Zhj4JKxbv7JAjVOri5yl%2FZKy0Tj%2FZrPjpVcmJG%2BcjSQak0C8FEy438I9KYRKjyazHg315OXzkvY7f%2BXq4sEk5WqdDp8fe%2Fzbw%2BPny775dO1cPve%2BI%2BPEq98lu3Gk5vkcvIyZooMp8fX5C%2Bjcwt1ISfG0mBIYTHfIwrAnQiHhPNQzchIQ%2BXTUQpgmnxbqwbE5RAYyjhd3WN3DSz5pDz%2F56B5DwdXq9umn2j4dyDMJ42wgmYFKRWeFwWbzdUHFhCo5hybZVSunMIPXtHJ1SYbVaNFnOfNwkE3%2BG4RA1odS4kz4T1SCrScmUxHBIxl9%2Fsyk4BM9%2FHV1GheWnpvr%2B1JYp1Zmy26DKno6NtqWnvY6esKNwJHBSZdE09R9DdmMBitlXSX%2B%2F0DqL1EitJ5OZJzeXWnRQ7apyia2aiovbNltcB5jcpntXPfmZe58qGV7TiKVStglsIB50NITgMFN4u7RfX%2FwkEp8vJG0jltX1nHK67fjVhZw3qB5ZZ11lIWgPtWH%2FjxkPKASw0Q8ihgOg%2BtH%2BL4zUxtgrkZSW29jBe1oZo%2FSbCeZvV9mud%2BJSI0kHXy%2BBvtZtwDICRj%2BEI9RxfQgCY%2BIr5jg1UuDeDIhkkH%2Bt5GrsJw6UGYZKBN3SkAhbFjbAsr9DdQmQN3TgBXBuKFRpJN28EH6WeRmbBhGnY08ZudhxLPLzsZDW8v%2BPlYeDlNCE0m%2BCpkouAwip9Gc%2B3DlTgofhGZ81Fww8cyyvp1ymgAAuFvSFxsfSt8LOmGcgc1s23nSt5T4%2BvqmOU075TXrelV%2Fjrem6Yod%2BC%2Bs6dqK5avLdipKbC1Vw%2Bi3Em%2BoYiDb2lYc00%2Bvb0yDWlWtLo2IpU%2FX2EIXNPRj%2Bax3x2m2o4hUp7rGBwYudBbUhS1JbnkMhf%2BkTTOmvsG5kR3%2FpY%2Fb4Dd0axj04po%2BSS%2BCs8JdmWZd2dX0UeAbR1StsR8syGW2dTi7TfZGMKn%2FJBnweTwNBSltn3qDP6HFOQvp8Wo5JQ2JYs%2FliV0lYdIVpoHMCw2mgnEVFe58pw1LSjrV0oiBizj8d%2FuslLLEJ32CJUyLobyDL%2BuA%2BWrbqICYWeKr7ZYIaxCvi34ZrJbThaO%2FYRoduHwOg1BxtA%2BgLAu%2Fjah6h50gZR8uUuZPXJZZdlnY3h1TkkZxqPYClWuZb4Oq3mEnUHWahKqzxTjold0Uws34KafGFNJh8IpHkLakdSD4e5R5J3yqpwaeOd%2Fu7Rors0qJ66GfYlXtAEmVvQOsnAPGqu14r4c%2Fuxms3BpWWGPV599jGtMFV1dnewl4lR1PFaItMeE2yYTbdEpURKJtbIcKr0aFpak4o7ulorRzakJZr0llvXcpm1sWwoKHf2Wxn1zxIeNMzYviFmwbaZwXWyrb4F0v8VpRYydu3zIaBAHXKyPvAKEkdkZDVf%2FtQYFqUNjJwieKtPRbZko4ZBRa39KbylMuJiScJy5C0eTN00HAZBvGDmAym4QJNRov1qWpEjnMBiPHISQOOwIBHU54WZFM2q%2FFl0qtzvQ2dh9GTf2Odh%2F3Om%2BIVOJBSBSxIfNJ6iMWHiTxJ8YnAqokWOwBGrtTfju5o1DUZIE3F6AxaIxiUmIUoalUS9zNC7x1l%2BGk0KhYcp1rDm4%2Fwb9TDhEmYnspkjj7yVIarc027U8M81V%2F0nYaKs7Wix6uRmNAtIdI0xGq%2FcbDTP%2FSpVfwJ%2BkPXeaJ0fgyDYjSPQZ7q92i%2FA1RQwTpouHih85p8%2BXPxXH%2FXw%3D%3D%3C%2Fdiagram%3E%3C%2Fmxfile%3E)

### Request Lifecycle Trace
1. **API Upload:** The user uploads the CSV to `POST /jobs/upload`.
2. **Persistence:** FastAPI accepts the file, writes an initial `Job` record (`status: pending`) to PostgreSQL, and enqueues the job UUID to Redis.
3. **Async Queue:** Redis handles the task delivery, and the Celery worker dequeues the job.
4. **Data Cleaning & Anomaly Detection:** The worker cleans the data using pandas and flags anomalies.
5. **LLM Processing:** The worker batches transactions and uses the Gemini 1.5 API for categorization and generating the narrative summary.
6. **Final Persistence:** The worker saves the processed transactions and summary back to PostgreSQL and updates the Job status to `completed`.
7. **Client Retrieval:** The user polls `GET /jobs/{job_id}/status` or `GET /jobs/{job_id}/results` to fetch the processed data.

### Why Celery + Redis?

- **Async processing:** CSV parsing, LLM calls, and DB inserts can take 15–60 seconds. Celery offloads this work so the API responds to the upload in under 2 seconds.
- **Horizontal scale:** Add more worker containers by scaling `docker compose up --scale worker=4`. No code changes needed.
- **Durability:** Redis persists the task queue; unprocessed tasks survive worker restarts.

### LLM Batching

All `Uncategorised` transactions are collected first, then sent to Gemini in batches of **≤ 20** per call. This means a 95-row CSV requires at most 2 LLM classification calls instead of up to 95. Each call uses 3-attempt exponential backoff (2s, 4s, 8s). Failures are graceful: individual transactions are marked `llm_failed=true` but the job continues.

---

## Setup & Run

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd transaction-pipeline

# 2. Copy and fill in your Gemini API key
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=your_actual_key

# 3. Start all services
docker compose up --build
```

> Wait for **"Application startup complete."** in the `api` logs (~30s on first run for image builds).

---

## Example curl Requests

```bash
# Upload a CSV and get a job_id
curl -X POST http://localhost:8000/jobs/upload \
  -F "file=@transactions.csv"

# Poll status (replace JOB_ID with the uuid from upload response)
curl http://localhost:8000/jobs/JOB_ID/status

# Get full results (available when status == "completed")
curl http://localhost:8000/jobs/JOB_ID/results

# List all jobs
curl "http://localhost:8000/jobs"

# Filter by status
curl "http://localhost:8000/jobs?status=completed"
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/jobs/upload` | Upload a CSV, create a job, enqueue processing |
| `GET` | `/jobs/{job_id}/status` | Poll job state and summary |
| `GET` | `/jobs/{job_id}/results` | Full results: transactions, anomalies, summary |
| `GET` | `/jobs` | List all jobs (optional `?status=` filter) |
| `GET` | `/health` | Liveness check |

Interactive API docs: **http://localhost:8000/docs**

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL async DSN (`postgresql+asyncpg://...`) |
| `CELERY_BROKER_URL` | Redis DSN for Celery broker |
| `CELERY_RESULT_BACKEND` | Redis DSN for Celery result storage |
| `GEMINI_API_KEY` | Google Gemini API key (free tier works) |

---

## Data Cleaning Rules

The pipeline handles these dirty patterns found in `transactions.csv`:

| Pattern | Example | Fix |
|---------|---------|-----|
| `DD-MM-YYYY` date | `04-09-2024` | Parsed with day-first |
| `YYYY/MM/DD` date | `2024/02/05` | Parsed with year-first |
| ISO date | `2024-07-15` | Accepted as-is |
| Dollar-prefixed amount | `$11325.79` | `$` stripped |
| Lowercase currency | `inr` | `.upper()` → `INR` |
| Lowercase status | `success` | `.upper()` → `SUCCESS` |
| Blank `txn_id` | ` ` | Stored as `null` |
| Blank `category` | ` ` | → `'Uncategorised'` |
| Exact duplicate rows | TXN1009 ×2 | `drop_duplicates()` |
| Duplicate `txn_id` | TXN1035 ×2 | `is_anomaly=true` |

## Anomaly Detection Rules

| Rule | Condition | Reason |
|------|-----------|--------|
| Statistical outlier | `amount > 3 × account_id median` | `Amount exceeds 3x account median` |
| Currency mismatch | `currency=USD` + domestic merchant | `USD currency for domestic-only merchant` |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI 0.111 |
| Database | PostgreSQL 15 |
| ORM | SQLAlchemy 2.x async + Alembic |
| Job Queue | Celery 5.x + Redis 7 |
| LLM | Google Gemini 1.5 Flash |
| Containerisation | Docker + Docker Compose v2 |
| Python | 3.11 |
