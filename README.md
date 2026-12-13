# End-to-End ETL Pipeline with Python and PostgreSQL

A portfolio project demonstrating an end-to-end Extract, Transform, and Load (ETL) pipeline using Python, Pandas, and PostgreSQL. The pipeline extracts data from CSV files, validates and transforms records, generates data quality reports, and loads valid data into a PostgreSQL database.

## Project Overview

This project simulates a small customer and order data processing workflow. It separates valid records from invalid records, records rejection reasons, and produces reconciliation summaries to help track data quality.

## Key Features

- **Data Extraction:** Read customer and order data from CSV files using Pandas.
- **Data Transformation:** Validate customer and order records and identify invalid data.
- **Data Quality Checks:** Handle missing customer information, duplicate IDs, invalid amounts, invalid dates, and orders referencing unknown customers.
- **Rejected Record Reports:** Export rejected customers and orders to CSV files with rejection reasons.
- **PostgreSQL Integration:** Load valid records into relational database tables using SQLAlchemy and Psycopg.
- **Duplicate-Safe Loading:** Upsert with `ON CONFLICT DO UPDATE`, only touching rows whose values changed; reports inserted/updated/unchanged counts.
- **Logging and Error Handling:** Record pipeline execution details and errors in a log file.
- **Automated Testing:** Use Pytest to validate transformation and data-quality rules.
- **Environment Configuration:** Store database connection settings in a `.env` file.

## Technology Stack

- Python
- Pandas
- PostgreSQL
- SQLAlchemy
- Psycopg
- python-dotenv
- Pytest
- Git and GitHub

## Project Structure

```text
end-to-end-etl-pipeline/
├── data/
│   ├── customers.csv
│   └── orders.csv
├── logs/
├── reports/
├── sql/
│   └── schema.sql
├── src/
│   ├── db.py
│   ├── init_db.py
│   ├── runs.py
│   ├── extract.py
│   ├── load.py
│   ├── logger_config.py
│   ├── report.py
│   └── transform.py
├── .github/workflows/ci.yml
├── pyproject.toml
├── tests/
│   └── test_transform.py
├── .env
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

## ETL Workflow

```text
CSV Source Files
       |
       v
     Extract
       |
       v
    Transform
       |
       +----------------------+
       |                      |
       v                      v
 Valid Records          Rejected Records
       |                      |
       v                      v
 PostgreSQL Database    CSV Quality Reports
       |
       v
 Pipeline Logs and Summary
```

## Data Quality Rules

The pipeline checks customer and order data for common data-quality problems.

### Customers

- Reject records with missing customer IDs, names or email addresses, and malformed emails.
- Emails are lower-cased; blank cities become NULL.
- Reject duplicate customer IDs after the first *valid* occurrence.
- Clean string fields by trimming surrounding whitespace.

### Orders

- Reject duplicate order IDs after the first occurrence.
- Reject invalid or non-positive order amounts.
- Reject invalid order dates.
- Reject orders with an unknown status (Completed, Pending, Shipped, Cancelled, Refunded; case-insensitive).
- Reject orders referencing customers that are in neither the current valid batch nor the database.

Rejected records include a `rejection_reason` field to explain why they failed validation.

## Prerequisites

Before running the project, install:

- Python 3.10 or newer
- PostgreSQL
- Git

You should also have access to a PostgreSQL database and permission to create tables.

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/83Maverick/end-to-end-etl-pipeline.git
cd end-to-end-etl-pipeline
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=etl_pipeline_db
DB_USER=postgres
DB_PASSWORD=your_local_password
```

Replace `your_local_password` with your local PostgreSQL password. Never commit your `.env` file or publish database credentials.

### 5. Create the database

Create an empty PostgreSQL database named `etl_pipeline_db` (or change `DB_NAME`). The tables (`customers`, `orders`, `etl_runs`) are created automatically from [sql/schema.sql](sql/schema.sql) on every run, or manually with:

```powershell
python -m src.init_db
```

### 6. Run the pipeline

```powershell
python main.py                         # full run
python main.py --dry-run               # validate and report, no database access
python main.py --input-dir C:/data/csvs --reports-dir C:/data/reports
```

Each run is recorded in the `etl_runs` table (status, source/valid/rejected counts, error message). Rejection reports are written to `reports/rejected_*.csv` (latest) and `reports/history/` (timestamped).

## Run Automated Tests

Execute the test suite with:

```powershell
python -m pytest -v
```

The suite (unit tests for extract, transform, reports and a dry-run end-to-end test, plus Postgres integration tests that use a throw-away schema and skip if no database is reachable) runs with `python -m pytest -v`. CI runs it with ruff on every push.

## Sample Data and Expected Results

The included sample CSV files contain five customer records and five order records.

| Dataset | Source Records | Valid Records | Rejected Records |
|---|---:|---:|---:|
| Customers | 5 | 4 | 1 |
| Orders | 5 | 3 | 2 |

These counts describe the included sample data. Database row counts may differ if the database already contains records.

## Output Files

After running the pipeline, check the following locations:

- `reports/rejected_customers.csv` — rejected customer records and reasons.
- `reports/rejected_orders.csv` — rejected order records and reasons.
- `logs/etl_pipeline.log` — execution logs and error details.

## Database Verification

Run these queries in pgAdmin to inspect the loaded data:

```sql
SELECT *
FROM public.customers
ORDER BY customer_id;

SELECT *
FROM public.orders
ORDER BY order_id;
```

## Design Notes

- Database credentials are loaded from environment variables.
- Database inserts are wrapped in a transaction so that a failed load can be rolled back.
- Existing primary keys are skipped using `ON CONFLICT DO NOTHING`.
- Rejected records are reported separately from valid records.
- The pipeline can be run repeatedly, but this implementation does not update existing records when their source values change.

## Future Improvements

- Add incremental ETL processing.
- Add database upsert logic for changed records.
- Introduce schema validation and stronger data-quality checks.
- Add integration tests for PostgreSQL loading.
- Add CI automation with GitHub Actions.
- Add pipeline metrics and monitoring.
- Containerize the application using Docker.

## Author

**83Maverick**

GitHub: https://github.com/83Maverick

---

*Built as a hands-on data engineering portfolio project to demonstrate ETL development, data validation, relational database integration, logging, and automated testing.*
