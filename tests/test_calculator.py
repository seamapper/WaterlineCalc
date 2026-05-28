"""Tests against MAC worksheet formulas."""

from waterline.calculator import WaterlineInputs, calculate_waterline


def test_linear_interpolation_and_waterline():
    """Bow/stern draft line; origin midway."""
    inputs = WaterlineInputs(
        draft_ref="Keel",
        mapping_origin="Granite Block / Physical Marker",
        origin_height=0.0,
        origin_distance_stern=50.0,
        origin_units="m",
        bow_draft=6.0,
        bow_distance_stern=100.0,
        bow_units="m",
        stern_draft=5.0,
        stern_distance_stern=0.0,
        stern_units="m",
    )
    result = calculate_waterline(inputs)
    assert result.error is None
    assert result.estimated_draft_at_origin == 5.5
    assert result.waterline_sis == -5.5


def test_feet_to_meters():
    inputs = WaterlineInputs(
        draft_ref="Keel",
        mapping_origin="Keel",
        origin_height=10.0,
        origin_distance_stern=0.0,
        origin_units="ft",
        bow_draft=20.0,
        bow_distance_stern=328.084,
        bow_units="ft",
        stern_draft=15.0,
        stern_distance_stern=0.0,
        stern_units="ft",
    )
    result = calculate_waterline(inputs)
    assert result.error is None
    assert abs(result.bow_x_m - 100.0) < 0.01
    assert abs(result.bow_z_m - 6.096) < 0.01
