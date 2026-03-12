"""
Unit tests for core services.
Tests parsing, grouping, and analytics logic.
Simple tests without complex fixtures - easy to understand.
"""
from app.utils import parse_point, is_within_tolerance


def test_parse_point_valid():
    """Test parsing a valid WKT POINT string."""

    print('Running test_parse_point_valid')
    lat, lon = parse_point("POINT (14.4973794438195 50.00136875782316)")
    assert abs(lat - 50.00136875782316) < 0.0001
    assert abs(lon - 14.4973794438195) < 0.0001
    print("test_parse_point_valid PASSED")


def test_parse_point_with_spaces():
    """Test parsing WKT with extra spaces."""

    print('Running test_parse_point_with_spaces')
    lat, lon = parse_point("POINT  (  14.5   50.1  )")
    assert abs(lat - 50.1) < 0.0001
    assert abs(lon - 14.5) < 0.0001
    print("test_parse_point_with_spaces PASSED")


def test_parse_point_invalid_format():
    """Test that invalid formats raise error."""

    print('Running test_parse_point_invalid_format')
    try:
        parse_point("invalid format")
        assert False, "Should have raised ValueError"
    except ValueError:
        print("test_parse_point_invalid_format PASSED")


def test_parse_point_out_of_bounds():
    """Test that out-of-bounds coordinates raise error."""

    print('Running test_parse_point_out_of_bounds')
    try:
        parse_point("POINT (200.0 50.0)")  # longitude > 180
        assert False, "Should have raised ValueError"
    except ValueError:
        print("test_parse_point_out_of_bounds PASSED")

def test_is_within_tolerance_close():
    """Test that close points are within tolerance."""

    print('Running test_is_within_tolerance_close')
    # Two points 0.005 degrees apart
    result = is_within_tolerance(50.0, 14.0, 50.005, 14.0, tolerance=0.01)
    assert result == True
    print("test_is_within_tolerance_close PASSED")


def test_is_within_tolerance_outside():
    """Test that distant points are outside tolerance."""

    print('Running test_is_within_tolerance_outside')
    # Points 0.02 degrees apart, outside tolerance
    result = is_within_tolerance(50.0, 14.0, 50.02, 14.0, tolerance=0.01)
    assert result == False
    print("test_is_within_tolerance_outside PASSED")


def test_is_within_tolerance_same():
    """Test that same points are within tolerance."""

    print('Running test_is_within_tolerance_same')
    result = is_within_tolerance(50.0, 14.0, 50.0, 14.0, tolerance=0.01)
    assert result == True
    print("test_is_within_tolerance_same PASSED")


# ============================================================================
# Run all tests
# ============================================================================

if __name__ == '__main__':
    print("Running tests")
    
    test_parse_point_valid()
    test_parse_point_with_spaces()
    test_parse_point_invalid_format()
    test_parse_point_out_of_bounds()
    test_is_within_tolerance_close()
    test_is_within_tolerance_outside()
    test_is_within_tolerance_same()
    
    print("All tests pass")
