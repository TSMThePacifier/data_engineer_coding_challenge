"""
Service for handling CSV data ingestion.
Reads CSV file, validates data, and inserts into database.
"""
import csv
import uuid
from datetime import datetime
from app.database import get_db
from app.utils import parse_point

# Store active ingestion tasks for real-time updates
active_ingestions = {}

def get_ingestion_status(task_id):
    """Get the current status of an ingestion task."""
    return active_ingestions.get(task_id, None)


def update_ingestion_progress(task_id, processed, total, error=None):
    """Update progress for an active ingestion task."""
    if task_id in active_ingestions:
        active_ingestions[task_id]['processed_records'] = processed
        active_ingestions[task_id]['total_records'] = total
        if error:
            active_ingestions[task_id]['error_msg'] = error
        # Update database
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE ingestion_log 
                SET processed_records = ?, error_msg = ?
                WHERE task_id = ?
            ''', (processed, error, task_id))


def ingest_csv_file(file_path):
    """
    Load trips from CSV file into the database.
    
    Creates an ingestion log entry, reads the CSV file row by row, parses and validates
    each row, inserts into the trips table, updates progress, and handles errors gracefully.
    
    Returns:
        task_id (str): Unique identifier for this ingestion job
    """
    task_id = str(uuid.uuid4())[:8]  # Short ID for tracking
    
    # Initialize task tracking
    active_ingestions[task_id] = {
        'task_id': task_id,
        'status': 'running',
        'processed_records': 0,
        'total_records': 0,
        'error_msg': None,
        'started_at': datetime.now().isoformat()
    }
    
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Create ingestion log entry
            cursor.execute('''
                INSERT INTO ingestion_log (task_id, status, total_records, processed_records)
                VALUES (?, ?, ?, ?)
            ''', (task_id, 'running', 0, 0))
            
            # Count total rows first (for progress reporting)
            total_rows = sum(1 for _ in open(file_path, 'r')) - 1  # -1 for header
            
            with open(file_path, 'r') as f:
                reader = csv.DictReader(f)
                rows_processed = 0
                rows_inserted = 0
                
                for row in reader:
                    try:
                        # Parse coordinates from WKT format
                        origin_lat, origin_lon = parse_point(row['origin_coord'])
                        dest_lat, dest_lon = parse_point(row['destination_coord'])
                        
                        # Insert into database
                        cursor.execute('''
                            INSERT INTO trips 
                            (region, origin_lat, origin_lon, destination_lat, destination_lon, 
                             trip_datetime, datasource)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            row['region'],
                            origin_lat,
                            origin_lon,
                            dest_lat,
                            dest_lon,
                            row['datetime'],
                            row['datasource']
                        ))
                        
                        rows_inserted += 1
                        rows_processed += 1
                        
                        # Update progress every 100 rows
                        if rows_processed % 100 == 0:
                            update_ingestion_progress(task_id, rows_processed, total_rows)
                            
                    except Exception as e:
                        print(f"Warning: Skipped row {rows_processed}: {str(e)}")
                        rows_processed += 1
                        continue
                
                # Commit all inserts
                conn.commit()
                
                # Update ingestion log with final status
                cursor.execute('''
                    UPDATE ingestion_log 
                    SET status = ?, processed_records = ?, finished_at = ?
                    WHERE task_id = ?
                ''', ('done', rows_inserted, datetime.now().isoformat(), task_id))
                
                # Update in-memory tracking
                active_ingestions[task_id]['status'] = 'done'
                active_ingestions[task_id]['processed_records'] = rows_inserted
                
                print(f"✓ Ingestion {task_id}: Inserted {rows_inserted} trips")
                
    except Exception as e:
        error_msg = f"Ingestion failed: {str(e)}"
        print(f"✗ {error_msg}")
        
        # Update status to failed
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE ingestion_log 
                SET status = ?, error_msg = ?, finished_at = ?
                WHERE task_id = ?
            ''', ('failed', error_msg, datetime.now().isoformat(), task_id))
        
        active_ingestions[task_id]['status'] = 'failed'
        active_ingestions[task_id]['error_msg'] = error_msg
    
    return task_id
