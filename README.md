# Data Engineering Challenge

A REST API for ingesting, grouping, and analyzing trip data.

## Test Everything

Run the test script

```cmd
.\run_tests.bat
```

If error like 'Expecting value: line 1 column 1 (char 0)' DO NOT PANIC
On one terminal start the API with python -m app.main
On a different terminal, run this script run_tests.bat

## Install

```cmd
pip install -r requirements.txt
```

## Run

```cmd
python -m app.main
```

The API will be available at http://localhost:5000

## Test

```cmd
python -m pytest .\tests\test_services.py
```

## API Endpoints

- GET /api/health - Health check
- POST /api/data_ingest - Start data ingestion
- GET /api/status - Check ingestion progress
- POST /api/group-trips - Group similar trips
- GET /api/weekly-average - Get weekly statistics
- GET /api/region-stats - Get region statistics
- GET /api/stats - Get overall statistics

## Docker

```cmd
docker build -t interview-api .
docker run -p 5000:5000 -v $(pwd)/data:/app/data interview-api
```

## Files

- app/ - Application code
- tests/ - Unit tests
- data/ - Data files
- queries.sql - SQL analysis queries
