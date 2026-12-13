# Tech Trends Radar — Simple Plan

On-command, dockerized fullstack data pipeline running locally against **AWS Emulator** (S3 + Glue + Athena).

## Folder Structure

```text
pipeline/
├── plan.md
├── docker-compose.yml
├── .gitignore
├── aws-emulator/
│   └── Dockerfile          # Builds AWS Emulator from the official Linux RPM
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt    # fastapi, uvicorn, boto3, httpx
│   ├── main.py             # API endpoints: run pipeline, status, Athena query
│   ├── aws_setup.py        # Idempotent startup: S3 bucket, Glue DB, Job, Crawler
│   └── glue_etl.py         # Glue pythonshell script uploaded to S3
└── frontend/
    ├── Dockerfile
    └── index.html          # Single-page UI (Run button, pipeline status, SQL query + table)
```

## Architecture (3 Containers)

1. **`aws-emulator`**
   - Runs AWS Emulator on port `9297` (bound to `127.0.0.1` on the host).
   - Mounts a shared local folder so the backend can read `ca.pem` and `emulator_credentials`.
2. **`backend` (FastAPI + `boto3`)**
   - On startup, initializes the S3 bucket, uploads `glue_etl.py` to S3, and creates the Glue Database, IAM role, Glue Job (`pythonshell`), and Glue Crawler (since emulator state is in-memory only).
   - Exposes 3 simple endpoints:
     - `POST /api/run` — fetches the 4 public feeds, saves raw JSON to S3, triggers the Glue Job, then triggers the Glue Crawler.
     - `GET /api/status` — reports the current step / latest Glue Job & Crawler state.
     - `POST /api/query` — runs an Athena SQL query and returns the result rows.
3. **`frontend` (Static HTML/JS)**
   - **"Run Pipeline"** button + status badge.
   - Preset query buttons (*Top Items*, *Search Keyword*, *By Source*) + custom SQL box.
   - Results table rendered from the Athena response.

## Data Pipeline Flow

1. **Ingest → `s3://<bucket>/raw/<run_id>/`**
   - Fetch JSON from:
     - **Hacker News** (`hn.algolia.com` front-page search endpoint)
     - **Lobsters** (`lobste.rs/hottest.json`)
     - **GitHub** (`api.github.com` search repositories created recently, sorted by stars)
     - **Wikimedia** (`wikimedia.org` daily pageviews for a small watchlist of techFROM centos:7
RUN yum update -y
RUN yum install -y epel-release
RUN yum install -y nginx
RUN yum install -y vim
WORKDIR /usr/share/nginx/html

RUN rm index.html
RUN touch index.html

EXPOSE 80/tcp

CMD ["nginx", "-g", "daemon off;"]
 topics; requires a custom `User-Agent` header)
2. **Transform (`Glue pythonshell`) → `s3://<bucket>/processed/`**
   - Reads the 4 raw JSON files, normalizes them into one flat CSV schema:
     `source, title, url, topic_or_lang, score, secondary_metric, fetched_at`
3. **Catalog (`Glue Crawler`) → Glue Data Catalog**
   - Scans `s3://<bucket>/processed/` and registers/updates the `tech_trends` table.
4. **Query (`Athena`) → Frontend**
   - Executes SQL against `tech_trends` and returns rows via `GetQueryResults`.

## Build Order

1. **Emulator container**: Build `aws-emulator` image and verify `GET /__admin/health` and `sts get-caller-identity` work.
2. **Ingest + S3**: Write the 4-API fetcher in `backend/main.py` and confirm raw JSON files land in S3.
3. **Glue ETL + Crawler**: Write `glue_etl.py` + `aws_setup.py`, run the job and crawler via `boto3`, and verify the table appears in Glue Catalog.
4. **Athena endpoint**: Add `/api/query` (`start_query_execution` → poll → `get_query_results`) and test a `SELECT` query.
5. **Frontend + Compose**: Wire up `frontend/index.html` and `docker-compose.yml` so everything starts with one command.

## Notes

- **In-memory state**: Restarting `aws-emulator` wipes all buckets, jobs, and tables, so `aws_setup.py` should safely handle creating resources if missing.
- **Git hygiene**: Never commit the generated `ca.pem`, `config`, or `emulator_credentials` files.
