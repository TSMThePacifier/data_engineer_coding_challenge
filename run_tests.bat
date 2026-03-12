@echo off
REM Test script for Windows Command Prompt

echo.
echo Running the complete test suite
echo.

REM Clean database
echo Cleaning up database
if exist data\app.db del data\app.db
if exist data\app.db-journal del data\app.db-journal

REM Run unit tests
echo Running unit tests
set PYTHONPATH=%cd%
python tests/test_services.py
echo.


REM Start API server
echo Starting the API server
start /B python -m app.main >nul 2>&1
timeout /t 3 >nul

REM PLEASE READ
REM If error like Expecting value: line 1 column 1 (char 0) DO NOT PANIC
REM On one terminal start the API with python -m app.main
REM Then run this script

REM Test health endpoint
echo Testing the health endpoint
curl -s http://localhost:5000/api/health | python -m json.tool
echo.

REM Start data ingestion
echo Starting data ingestion
for /f "delims=" %%i in ('curl -s -X POST http://localhost:5000/api/data_ingest -H "Content-Type: application/json" -d "{\"file_path\":\"data/trips.csv\"}" ^| python -c "import sys, json; print(json.load(sys.stdin).get('task_id', ''))"') do set TASK_ID=%%i
echo.

REM Wait for ingestion
echo Waiting for ingestion to complete
timeout /t 3 >nul
echo.

REM Check status
echo Checking ingestion status
curl -s "http://localhost:5000/api/status?task_id=%TASK_ID%" | python -m json.tool
echo.

REM Group trips
echo Grouping the trips
curl -s -X POST "http://localhost:5000/api/group-trips?tolerance=0.01" | python -m json.tool
echo.

REM Get weekly average
echo Getting weekly average by region
curl -s "http://localhost:5000/api/weekly-average?region=Prague" | python -m json.tool
echo.

REM Get stats
echo Getting overall statistics
curl -s "http://localhost:5000/api/stats" | python -m json.tool
echo.

echo.
echo All tests completed!
echo.