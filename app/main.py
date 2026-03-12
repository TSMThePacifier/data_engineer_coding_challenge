"""
Main Flask REST API application.
Handles HTTP requests for data ingestion, status, and analytics.
"""
import json
import threading
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from app.database import init_db, get_db
from app.ingest_service import ingest_csv_file, get_ingestion_status, active_ingestions
from app.grouping_service import group_trips, get_grouped_trips
from app.analytics_service import get_weekly_average, get_region_stats

app = Flask(__name__)
CORS(app)

# Initialize database on startup
init_db()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def ingest_and_group_trips(task_id):
    """
    Wait for ingestion to complete, then automatically group the trips.
    This runs in a background thread after data ingestion starts.
    """
    # Wait for ingestion to complete
    while active_ingestions.get(task_id, {}).get('status') == 'running':
        pass
    # Then group the trips
    group_trips()


# ============================================================================
# REST API ENDPOINTS
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Simple health check endpoint."""
    return jsonify({'status': 'ok', 'message': 'API is running'})


@app.route('/api/data_ingest', methods=['POST'])
def data_ingest():
    """
    Start loading data from CSV file.
    
    Request JSON:
        {
            "file_path": "/path/to/trips.csv"
        }
    
    Response:
        {
            "task_id": "abc123",
            "status": "pending",
            "message": "Ingestion started"
        }
    """
    try:
        data = request.get_json()
        file_path = data.get('file_path')
        
        if not file_path:
            return jsonify({'error': 'file_path is required'}), 400
        
        # Start ingestion in background thread
        task_id = ingest_csv_file(file_path)
        
        # After ingestion completes, automatically group the trips
        thread = threading.Thread(target=ingest_and_group_trips, args=(task_id,), daemon=True)
        thread.start()
        
        return jsonify({
            'task_id': task_id,
            'status': 'pending',
            'message': 'Ingestion started. Check /api/status for progress.'
        }), 202  # 202 = Accepted (async operation)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/status', methods=['GET'])
def get_status():
    """
    Check the status of an ingestion task.
    
    Query params:
        task_id: The task ID returned from /api/data_ingest
    
    Response:
        {
            "task_id": "abc123",
            "status": "running" | "done" | "failed",
            "processed_records": 500,
            "total_records": 1000,
            "percentage": 50,
            "error_msg": null
        }
    """
    try:
        task_id = request.args.get('task_id')
        
        if not task_id:
            return jsonify({'error': 'task_id query parameter is required'}), 400
        
        status = get_ingestion_status(task_id)
        
        if not status:
            return jsonify({'error': f'Task {task_id} not found'}), 404
        
        # Calculate percentage
        percentage = 0
        if status.get('total_records', 0) > 0:
            percentage = round(
                (status.get('processed_records', 0) / status['total_records']) * 100
            )
        
        return jsonify({
            'task_id': task_id,
            'status': status['status'],
            'processed_records': status.get('processed_records', 0),
            'total_records': status.get('total_records', 0),
            'percentage': percentage,
            'error_msg': status.get('error_msg')
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ingest-events', methods=['GET'])
def ingest_events():
    """
    Server-Sent Events endpoint for real-time ingestion updates.
    No polling needed - updates are pushed to client.
    
    Query params:
        task_id: The task ID to watch
    
    Returns: Event stream with progress updates
    """
    task_id = request.args.get('task_id')
    
    if not task_id:
        return jsonify({'error': 'task_id query parameter is required'}), 400
    
    def generate_events():
        """Generate SSE events for client."""
        last_percentage = -1
        
        while True:
            status = get_ingestion_status(task_id)
            
            if not status:
                yield f'data: {json.dumps({"error": "Task not found"})}\n\n'
                break
            
            # Calculate percentage
            percentage = 0
            if status.get('total_records', 0) > 0:
                percentage = round(
                    (status.get('processed_records', 0) / status['total_records']) * 100
                )
            
            # Only send update if percentage changed
            if percentage != last_percentage:
                last_percentage = percentage
                data = {
                    'task_id': task_id,
                    'status': status['status'],
                    'processed': status.get('processed_records', 0),
                    'total': status.get('total_records', 0),
                    'percentage': percentage
                }
                yield f'data: {json.dumps(data)}\n\n'
            
            # Stop if ingestion is done
            if status['status'] in ['done', 'failed']:
                break
            
            # Check every 0.5 seconds
            import time
            time.sleep(0.5)
    
    return Response(generate_events(), mimetype='text/event-stream')


@app.route('/api/weekly-average', methods=['GET'])
def weekly_average():
    """
    Get weekly average trips for a region or bounding box.
    
    Query params:
        region: (optional) Region name
        lat_min, lat_max, lon_min, lon_max: (optional) Bounding box
    
    Response:
        {
            "total_trips": 1000,
            "unique_hours": 24,
            "estimated_daily_average": 42.5,
            "num_groups": 150
        }
    """
    try:
        region = request.args.get('region')
        lat_min = request.args.get('lat_min', type=float)
        lat_max = request.args.get('lat_max', type=float)
        lon_min = request.args.get('lon_min', type=float)
        lon_max = request.args.get('lon_max', type=float)
        
        result = get_weekly_average(
            region=region,
            lat_min=lat_min,
            lat_max=lat_max,
            lon_min=lon_min,
            lon_max=lon_max
        )
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/region-stats', methods=['GET'])
def region_stats():
    """
    Get comprehensive statistics for a region.
    
    Query params:
        region: Region name (required)
    
    Response:
        {
            "region": "Prague",
            "total_trips": 1000,
            "unique_datasources": ["funny_car", "cheap_mobile"],
            "datasource_counts": {"funny_car": 600, "cheap_mobile": 400},
            "num_grouped_routes": 50,
            "top_routes": [...]
        }
    """
    try:
        region = request.args.get('region')
        
        if not region:
            return jsonify({'error': 'region query parameter is required'}), 400
        
        result = get_region_stats(region)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/grouped-trips', methods=['GET'])
def grouped_trips_endpoint():
    """Get all grouped trips, optionally filtered by region."""
    try:
        region = request.args.get('region')
        grouped = get_grouped_trips(region=region)
        
        return jsonify({
            'total_groups': len(grouped),
            'groups': grouped
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/group-trips', methods=['POST'])
def group_trips_endpoint():
    """Manually trigger grouping of trips."""
    try:
        tolerance = request.args.get('tolerance', 0.01, type=float)
        num_groups = group_trips(proximity_tolerance=tolerance)
        
        return jsonify({
            'message': f'Grouped trips with tolerance {tolerance}',
            'groups_created': num_groups,
            'tolerance': tolerance
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def overall_stats():
    """Get overall statistics about all data."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) as count FROM trips')
            total_trips = cursor.fetchone()['count']
            
            cursor.execute('SELECT DISTINCT region FROM trips')
            regions = [row['region'] for row in cursor.fetchall()]
            
            cursor.execute('SELECT COUNT(*) as count FROM grouped_trips')
            total_groups = cursor.fetchone()['count']
            
            return jsonify({
                'total_trips': total_trips,
                'regions': regions,
                'num_regions': len(regions),
                'total_groups': total_groups
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors."""
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
