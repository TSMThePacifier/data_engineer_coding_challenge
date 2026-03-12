"""
Service for grouping similar trips together.
Groups trips by location and time of day.
"""
from app.database import get_db
from collections import Counter


def group_trips(proximity_tolerance=0.01):
    """
    Group similar trips together.
    
    Similar trips are those with:
    - Same region
    - Similar origin location (within tolerance)
    - Similar destination location (within tolerance)
    - Same hour of day
    
    Args:
        proximity_tolerance: degrees (0.01 = ~1km). Adjust this to group trips:
            - 0.005: Very strict, only trips very close together
            - 0.01: Default, groups trips ~1km apart
            - 0.05: Loose, groups trips ~5km apart
            - 0.1: Very loose, groups trips ~10km apart
    """
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Clear existing grouped trips
        cursor.execute('DELETE FROM grouped_trips')
        
        # Fetch all trips
        cursor.execute('SELECT * FROM trips ORDER BY region, origin_lat, origin_lon')
        trips = cursor.fetchall()
        
        # Dictionary to collect groups
        groups = {}
        
        for trip in trips:
            # Extract hour from datetime
            try:
                trip_hour = int(trip['trip_datetime'].split()[1].split(':')[0])
            except:
                trip_hour = 0

            # Round coordinates to tolerance level
            # This groups nearby coordinates together
            origin_lat_group = round(trip['origin_lat'] / proximity_tolerance)
            origin_lon_group = round(trip['origin_lon'] / proximity_tolerance)
            dest_lat_group = round(trip['destination_lat'] / proximity_tolerance)
            dest_lon_group = round(trip['destination_lon'] / proximity_tolerance)
            
            # Create a key that represents a group
            group_key = (
                trip['region'],
                origin_lat_group,
                origin_lon_group,
                dest_lat_group,
                dest_lon_group,
                trip_hour
            )
            
            # Add trip to group
            if group_key not in groups:
                groups[group_key] = {
                    'region': trip['region'],
                    'origin_lat': trip['origin_lat'],
                    'origin_lon': trip['origin_lon'],
                    'destination_lat': trip['destination_lat'],
                    'destination_lon': trip['destination_lon'],
                    'hour': trip_hour,
                    'count': 0,
                    'datasources': []
                }
            
            groups[group_key]['count'] += 1
            if trip['datasource']:
                groups[group_key]['datasources'].append(trip['datasource'])
        
        # Insert grouped trips into database
        for group_key, group_data in groups.items():
            # Find most common datasource
            most_common_datasource = None
            if group_data['datasources']:
                most_common_datasource = Counter(group_data['datasources']).most_common(1)[0][0]
            
            cursor.execute('''
                INSERT INTO grouped_trips 
                (region, origin_lat, origin_lon, destination_lat, destination_lon, 
                 time_of_day, num_trips, most_common_datasource)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                group_data['region'],
                group_data['origin_lat'],
                group_data['origin_lon'],
                group_data['destination_lat'],
                group_data['destination_lon'],
                f"{group_data['hour']:02d}:00",
                group_data['count'],
                most_common_datasource
            ))
        
        conn.commit()
        print(f"✓ Grouped trips: Created {len(groups)} groups from {len(trips)} trips")
        return len(groups)


def get_grouped_trips(region=None):
    """Get all grouped trips, optionally filtered by region."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        if region:
            cursor.execute(
                'SELECT * FROM grouped_trips WHERE region = ? ORDER BY num_trips DESC',
                (region,)
            )
        else:
            cursor.execute('SELECT * FROM grouped_trips ORDER BY num_trips DESC')
        
        return [dict(row) for row in cursor.fetchall()]
