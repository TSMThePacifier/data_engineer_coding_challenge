"""
Utility functions for coordinate handling.
Parses WKT POINT format and validates coordinates.
"""
import re


def parse_point(point_string):
    """
    Parse WKT POINT format to latitude and longitude.
    
    WKT format: "POINT (longitude latitude)"
    Returns: (latitude, longitude) as floats
    
    Example:
        >>> parse_point("POINT (14.4973794438195 50.00136875782316)")
        (50.00136875782316, 14.4973794438195)
    """
    try:
        # Extract numbers from "POINT (lon lat)" - handles extra spaces
        match = re.match(r'POINT\s*\(\s*([-\d.]+)\s+([-\d.]+)\s*\)', point_string.strip())
        if not match:
            raise ValueError(f"Invalid WKT format: {point_string}")
        
        lon = float(match.group(1))
        lat = float(match.group(2))
        
        # Basic validation
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Coordinates out of bounds: lat={lat}, lon={lon}")
        
        return lat, lon
    except Exception as e:
        raise ValueError(f"Failed to parse coordinates '{point_string}': {str(e)}")


def is_within_tolerance(lat1, lon1, lat2, lon2, tolerance):
    """
    Check if two coordinate pairs are within a tolerance distance.
    
    tolerance: degrees (0.01 = ~1km at equator)
    """
    lat_diff = abs(lat1 - lat2)
    lon_diff = abs(lon1 - lon2)
    return lat_diff <= tolerance and lon_diff <= tolerance
