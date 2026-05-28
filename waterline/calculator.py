"""Core calculations matching the MAC Kongsberg waterline worksheet."""

from __future__ import annotations

from dataclasses import dataclass


DRAFT_REF_OPTIONS = [
    "Keel",
    "Rudder",
    "Sonar pod / gondola",
    "Drop keel in known position",
    "Virtual point in air",
    "Unknown",
]

ORIGIN_OPTIONS = [
    "Granite Block / Physical Marker",
    "Center of gravity",
    "Virtual point in air",
    "Motion sensor",
    "Sonar pod / gondola",
    "Keel",
    "Drop keel in known position",
    "TX array",
    "RX array",
    "Antenna",
    "Same as Draft Ref",
    "Unknown",
]

LENGTH_UNITS = ["m", "ft"]
DRAFT_UNITS = ["none", "m", "ft"]


def scale_to_meters(unit: str) -> float:
    """Worksheet scale factor F (rows 28, 33, 34): meters per input unit."""
    if unit == "none":
        return 0.0
    if unit == "m":
        return 1.0
    return 0.3048


def scale_row35(unit: str) -> float:
    """Worksheet scale factor F35 (estimated draft row)."""
    if unit == "none":
        return 0.0
    if unit == "m":
        return 1.0
    return 3.28084


def origin_height_message(draft_ref: str, mapping_origin: str) -> str:
    """Cell C24 message."""
    if draft_ref == mapping_origin:
        return (
            "Mapping system origin height and draft ref. are the SAME. "
            "Verify this interpretation. Enter 0 for 'Height above draft ref' "
            "and add alongship position in Step 2."
        )
    return (
        "Review the mapping system ref. frame carefully. Enter the mapping "
        "system origin height ABOVE the draft ref. and add alongship position in Step 2."
    )


@dataclass(frozen=True)
class WaterlineInputs:
    draft_ref: str
    mapping_origin: str
    origin_height: float
    origin_distance_stern: float
    origin_units: str
    bow_draft: float
    bow_distance_stern: float
    bow_units: str
    stern_draft: float
    stern_distance_stern: float
    stern_units: str


@dataclass(frozen=True)
class WaterlineResult:
    origin_x_m: float
    origin_z_m: float
    bow_x_m: float
    bow_z_m: float
    stern_x_m: float
    stern_z_m: float
    estimated_draft_at_origin: float | None
    estimated_draft_x_m: float
    waterline_sis: float | None
    bow_x_from_origin: float | None
    bow_z_down_from_origin: float | None
    stern_x_from_origin: float | None
    stern_z_down_from_origin: float | None
    error: str | None = None


def calculate_waterline(inputs: WaterlineInputs) -> WaterlineResult:
    """Replicate worksheet formulas for rows 28–41."""
    f_origin = scale_to_meters(inputs.origin_units)
    origin_x_m = inputs.origin_distance_stern * f_origin
    origin_z_m = inputs.origin_height * f_origin

    f_bow = scale_to_meters(inputs.bow_units)
    bow_x_m = inputs.bow_distance_stern * f_bow
    bow_z_m = inputs.bow_draft * f_bow

    f_stern = scale_to_meters(inputs.stern_units)
    stern_x_m = inputs.stern_distance_stern * f_stern
    stern_z_m = inputs.stern_draft * f_stern

    estimated_draft_at_origin: float | None = None
    error: str | None = None

    if inputs.bow_units == "none" or inputs.stern_units == "none":
        error = "Bow and stern draft readings must use units 'm' or 'ft' (not 'none')."
    elif bow_x_m == stern_x_m:
        error = (
            "Bow and stern alongship positions are identical; cannot interpolate "
            "draft at the mapping system origin."
        )
    else:
        # C35: G28*(H33-H34)/(G33-G34) + H34  (stern at X=0 simplifies when G34=0)
        estimated_draft_at_origin = (
            origin_x_m * (bow_z_m - stern_z_m) / (bow_x_m - stern_x_m) + stern_z_m
        )

    estimated_draft_x_m = inputs.origin_distance_stern * scale_row35("m")

    waterline_sis: float | None = None
    bow_x_from_origin: float | None = None
    bow_z_down: float | None = None
    stern_x_from_origin: float | None = None
    stern_z_down: float | None = None

    if estimated_draft_at_origin is not None:
        # E41: -1*(C35-C28) using raw height/draft values as in the sheet
        waterline_sis = -1.0 * (estimated_draft_at_origin - inputs.origin_height)
        bow_x_from_origin = bow_x_m - estimated_draft_x_m
        bow_z_down = -1.0 * (bow_z_m - origin_z_m)
        stern_x_from_origin = stern_x_m - estimated_draft_x_m
        stern_z_down = -1.0 * (stern_z_m - origin_z_m)

    return WaterlineResult(
        origin_x_m=origin_x_m,
        origin_z_m=origin_z_m,
        bow_x_m=bow_x_m,
        bow_z_m=bow_z_m,
        stern_x_m=stern_x_m,
        stern_z_m=stern_z_m,
        estimated_draft_at_origin=estimated_draft_at_origin,
        estimated_draft_x_m=estimated_draft_x_m,
        waterline_sis=waterline_sis,
        bow_x_from_origin=bow_x_from_origin,
        bow_z_down_from_origin=bow_z_down,
        stern_x_from_origin=stern_x_from_origin,
        stern_z_down_from_origin=stern_z_down,
        error=error,
    )
