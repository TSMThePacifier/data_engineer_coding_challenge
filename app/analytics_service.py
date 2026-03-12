"""
Service for calculating analytics on trip data.
Provides weekly averages, region statistics, etc.
"""
from app.database import get_db


def get_weekly_average(region=None, lat_min=None, lat_max=None, lon_min=None, lon_max=None):
    """
    Calculate average number of trips per day for a week, optionally filtered.
    
    Can filter by:
    - region: specific region name
    - bounding box: lat_min, lat_max, lon_min, lon_max
    
    Returns:
        Dictionary with statistics
    """
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Build query
        query = 'SELECT * FROM grouped_trips WHERE 1=1'
        params = []
        
        if region:
            query += ' AND region = ?'
            params.append(region)
        
        if lat_min:
            query += ' AND origin_lat >= ? AND destination_lat >= ?'
            params.extend([lat_min, lat_min])
        if lat_max:
            query += ' AND origin_lat <= ? AND destination_lat <= ?'
            params.extend([lat_max, lat_max])
        if lon_min:
            query += ' AND origin_lon >= ? AND destination_lon >= ?'
            params.extend([lon_min, lon_min])
        if lon_max:
            query += ' AND origin_lon <= ? AND destination_lon <= ?'
            params.extend([lon_max, lon_max])
        
        cursor.execute(query, params)
        grouped_trips = cursor.fetchall()
        
        total_trips = sum(row['num_trips'] for row in grouped_trips)
        num_hours = len(set(row['time_of_day'] for row in grouped_trips))
        
        # Average per hour = total_trips / num_hours
        # Average per day = (total_trips / num_hours) * 24
        avg_per_day = (total_trips / num_hours * 24) if num_hours > 0 else 0
        
        # Build response - only include bounding box if it was provided
        response = {
            'total_trips': total_trips,
            'unique_hours': num_hours,
            'estimated_daily_average': round(avg_per_day, 2),
            'num_groups': len(grouped_trips)
        }
        
        # Add region filter if provided
        if region:
            response['region'] = region
        
        # Add bounding box only if any coordinates were provided
        if lat_min or lat_max or lon_min or lon_max:
            response['bounding_box'] = {
                'lat_min': lat_min,
                'lat_max': lat_max,
                'lon_min': lon_min,
                'lon_max': lon_max
            }
        
        return response


def get_region_stats(region):
    """Get comprehensive statistics for a specific region."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Get all trips for region
        cursor.execute('SELECT * FROM trips WHERE region = ?', (region,))
        trips = cursor.fetchall()
        
        # Get grouped trips for region
        cursor.execute('SELECT * FROM grouped_trips WHERE region = ? ORDER BY num_trips DESC', (region,))
        grouped = cursor.fetchall()
        
        # Count datasources
        datasource_counts = {}
        for trip in trips:
            ds = trip['datasource']
            datasource_counts[ds] = datasource_counts.get(ds, 0) + 1
        
        # Get top routes
        top_routes = [
            {
                'origin': [dict(row)['origin_lon'], dict(row)['origin_lat']],
                'destination': [dict(row)['destination_lon'], dict(row)['destination_lat']],
                'time_of_day': dict(row)['time_of_day'],
                'trip_count': dict(row)['num_trips']
            }
            for row in grouped[:5]
        ]
        
        return {
            'region': region,
            'total_trips': len(trips),
            'unique_datasources': list(datasource_counts.keys()),
            'datasource_counts': datasource_counts,
            'num_grouped_routes': len(grouped),
            'top_routes': top_routes
        }
