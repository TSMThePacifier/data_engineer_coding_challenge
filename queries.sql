-- Latest Datasource by Top Regions
WITH region_counts AS (
    SELECT 
        region,
        COUNT(*) as trip_count,
        ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as rank
    FROM trips
    GROUP BY region
),
top_two_regions AS (
    SELECT region
    FROM region_counts
    WHERE rank <= 2
)

SELECT 
    t.region,
    t.datasource,
    MAX(t.trip_datetime) as latest_timestamp
FROM trips t
WHERE t.region IN (SELECT region FROM top_two_regions)
GROUP BY t.region, t.datasource
ORDER BY t.region, latest_timestamp DESC;


-- Regions with Cheap Mobile Datasource
SELECT DISTINCT
    region
FROM trips
WHERE datasource = 'cheap_mobile'
ORDER BY region;


-- Trip distribution by datasource
SELECT 
    datasource,
    COUNT(*) as total_trips,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM trips), 2) as percentage
FROM trips
GROUP BY datasource
ORDER BY total_trips DESC;


-- Most common routes (origin-destination pairs)
SELECT 
    origin_lat,
    origin_lon,
    destination_lat,
    destination_lon,
    COUNT(*) as trip_count
FROM trips
GROUP BY origin_lat, origin_lon, destination_lat, destination_lon
ORDER BY trip_count DESC
LIMIT 10;


-- Time of day analysis (which hours have most trips)
SELECT 
    SUBSTR(trip_datetime, 12, 2) as hour,
    COUNT(*) as trip_count
FROM trips
WHERE trip_datetime IS NOT NULL
GROUP BY SUBSTR(trip_datetime, 12, 2)
ORDER BY trip_count DESC;


-- Regional statistics
SELECT 
    region,
    COUNT(*) as total_trips,
    COUNT(DISTINCT datasource) as unique_datasources,
    COUNT(DISTINCT SUBSTR(trip_datetime, 1, 10)) as days_with_trips
FROM trips
GROUP BY region
ORDER BY total_trips DESC;


-- Data quality check
SELECT 
    'Total trips' as metric,
    COUNT(*) as value
FROM trips

UNION ALL

SELECT 
    'Trips with missing origin',
    COUNT(*) 
FROM trips 
WHERE origin_lat IS NULL OR origin_lon IS NULL

UNION ALL

SELECT 
    'Trips with missing destination',
    COUNT(*) 
FROM trips 
WHERE destination_lat IS NULL OR destination_lon IS NULL

UNION ALL

SELECT 
    'Trips with missing datetime',
    COUNT(*) 
FROM trips 
WHERE trip_datetime IS NULL

UNION ALL

SELECT 
    'Trips with missing datasource',
    COUNT(*) 
FROM trips 
WHERE datasource IS NULL;


-- Compare raw trips vs grouped trips
SELECT 
    'Raw trips table' as metric,
    COUNT(*) as count
FROM trips

UNION ALL

SELECT 
    'Grouped trips table',
    COUNT(*) 
FROM grouped_trips;


-- Grouping efficiency (compression ratio)
SELECT 
    SUM(num_trips) as total_trips_in_groups,
    COUNT(*) as total_groups,
    ROUND(SUM(num_trips) / COUNT(*), 2) as avg_trips_per_group,
    ROUND(SUM(num_trips) * 100.0 / (SELECT COUNT(*) FROM trips), 2) as coverage_percentage
FROM grouped_trips;


-- Check if any groups are incomplete
SELECT 
    region,
    COUNT(*) as groups_in_region,
    SUM(num_trips) as total_trips,
    ROUND(AVG(num_trips), 2) as avg_trips_per_group
FROM grouped_trips
GROUP BY region
ORDER BY region;
