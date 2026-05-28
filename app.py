"""Streamlit app for the MAC Kongsberg EM waterline worksheet."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

from waterline.calculator import (
    DRAFT_REF_OPTIONS,
    ORIGIN_OPTIONS,
    DRAFT_UNITS,
    LENGTH_UNITS,
    WaterlineInputs,
    calculate_waterline,
    origin_height_message,
)
from waterline.plot import make_waterline_figure

DATA_FILE = Path(__file__).parent / "data" / "waterline_worksheet.xlsx"

st.set_page_config(
    page_title="Kongsberg Waterline Calculator",
    page_icon="🌊",
    layout="wide",
)

st.title("Kongsberg Waterline Worksheet")
st.caption(
    "Multibeam Advisory Committee — translate draft readings into the "
    "**Waterline** parameter for Kongsberg SIS (meters, positive **down** from "
    "the mapping system origin)."
)

with st.expander("Purpose and warnings", expanded=False):
    st.markdown(
        """
- **Waterline** is the vertical offset from the mapping system reference frame to
  the sea surface in normal trim.
- Entered in **meters**, positive **down** from the mapping system origin. If the
  sea surface is above the origin, waterline is **negative**.
- Errors in waterline affect reported depths and refraction correction.
- More information:
  [Dimensional Control — Waterline](https://github.com/oceanmapping/community/wiki/Dimensional-Control#waterline)
- Working draft — feedback: mac-help@unols.org
        """
    )

st.markdown("---")

col_left, col_right = st.columns([1.1, 0.9])

with col_left:
    st.subheader("Step 1 — Reference frames")
    c1, c2 = st.columns(2)
    with c1:
        draft_ref = st.selectbox(
            "Reference for vessel draft readings",
            DRAFT_REF_OPTIONS,
            index=DRAFT_REF_OPTIONS.index("Keel"),
            help="Typically the keel or deepest part of the hull.",
        )
    with c2:
        mapping_origin = st.selectbox(
            "Mapping system origin (where Z=0)",
            ORIGIN_OPTIONS,
            index=ORIGIN_OPTIONS.index("Granite Block / Physical Marker"),
            help="Origin of the mapping system reference frame in SIS.",
        )

    st.info(origin_height_message(draft_ref, mapping_origin))

    st.subheader("Step 2 — Mapping system origin offsets")
    st.caption(
        "Height above the draft reference (not waterline) and alongship distance from stern."
    )
    o1, o2, o3 = st.columns([1, 1, 0.6])
    with o1:
        origin_height = st.number_input(
            "Height above draft ref.",
            value=0.0,
            format="%.4f",
            help="Decimal feet or meters, per units selected.",
        )
    with o2:
        origin_distance_stern = st.number_input(
            "Distance from stern (alongship)",
            value=0.0,
            format="%.4f",
        )
    with o3:
        origin_units = st.selectbox("Units", LENGTH_UNITS, index=0, key="origin_units")

    st.subheader("Step 3 — Draft readings (normal trim)")
    st.caption(
        "Average port/starboard readings at each location. Draft is interpolated "
        "at the mapping system origin."
    )

    st.markdown("**Bow draft reading**")
    b1, b2, b3 = st.columns([1, 1, 0.6])
    with b1:
        bow_draft = st.number_input("Draft reading (bow)", value=0.0, format="%.4f", key="bow_d")
    with b2:
        bow_distance_stern = st.number_input(
            "Distance from stern (bow)", value=0.0, format="%.4f", key="bow_x"
        )
    with b3:
        bow_units = st.selectbox("Units", DRAFT_UNITS, index=1, key="bow_u")

    st.markdown("**Stern draft reading**")
    s1, s2, s3 = st.columns([1, 1, 0.6])
    with s1:
        stern_draft = st.number_input("Draft reading (stern)", value=0.0, format="%.4f", key="stern_d")
    with s2:
        stern_distance_stern = st.number_input(
            "Distance from stern (stern)", value=0.0, format="%.4f", key="stern_x"
        )
    with s3:
        stern_units = st.selectbox("Units", DRAFT_UNITS, index=1, key="stern_u")

inputs = WaterlineInputs(
    draft_ref=draft_ref,
    mapping_origin=mapping_origin,
    origin_height=origin_height,
    origin_distance_stern=origin_distance_stern,
    origin_units=origin_units,
    bow_draft=bow_draft,
    bow_distance_stern=bow_distance_stern,
    bow_units=bow_units,
    stern_draft=stern_draft,
    stern_distance_stern=stern_distance_stern,
    stern_units=stern_units,
)
result = calculate_waterline(inputs)

with col_right:
    st.subheader("Step 4 — Waterline for SIS")

    if result.error:
        st.error(result.error)
    elif result.waterline_sis is not None:
        st.metric(
            label="Waterline for SIS (m, +DOWN at origin)",
            value=f"{result.waterline_sis:.4f}",
        )
        st.success(
            f"Enter **{result.waterline_sis:.4f} m** in Kongsberg SIS as the Waterline parameter."
        )

    st.markdown("#### Calculated Values")
    rows = [
        ("Mapping origin X (m, +FWD from stern)", result.origin_x_m),
        ("Mapping origin Z (m, +UP from draft ref)", result.origin_z_m),
        ("Bow X (m)", result.bow_x_m),
        ("Bow Z (m, +UP from draft ref)", result.bow_z_m),
        ("Stern X (m)", result.stern_x_m),
        ("Stern Z (m, +UP from draft ref)", result.stern_z_m),
    ]
    if result.estimated_draft_at_origin is not None:
        rows.append(
            ("Estimated draft at origin (m)", result.estimated_draft_at_origin)
        )
    st.table(
        {
            "Quantity": [r[0] for r in rows],
            "Value": [f"{r[1]:.4f}" for r in rows],
        }
    )

    if result.waterline_sis is not None:
        st.markdown("#### Mapping frame (+DOWN from origin)")
        st.table(
            {
                "Point": ["Bow", "Stern", "Waterline (SIS)"],
                "X (m, +FWD)": [
                    f"{result.bow_x_from_origin:.4f}",
                    f"{result.stern_x_from_origin:.4f}",
                    f"{result.estimated_draft_x_m:.4f}",
                ],
                "Z (m, +DOWN)": [
                    f"{result.bow_z_down_from_origin:.4f}",
                    f"{result.stern_z_down_from_origin:.4f}",
                    f"{result.waterline_sis:.4f}",
                ],
            }
        )

st.markdown("---")
st.subheader("Draft profile plot")

fig = make_waterline_figure(result, figsize=(8, 4))
if fig is None:
    st.caption("Enter valid bow and stern readings to display the plot.")
else:
    st.pyplot(fig)
    plt.close(fig)
    st.caption(
        "Plot uses +DOWN on the vertical axis (Kongsberg convention). "
        "The waterline intercept at X=0 is the SIS Waterline value."
    )

with st.sidebar:
    st.header("About")
    st.markdown(
        """
This app implements the
[MAC waterline worksheet](https://github.com/oceanmapping/community)
for Kongsberg EM multibeam systems.

**Color key (spreadsheet):**
- Green — ship / survey inputs
- Yellow — review carefully
- Blue — waterline for SIS

**Source file:** `data/waterline_worksheet.xlsx`
        """
    )
    if DATA_FILE.exists():
        with open(DATA_FILE, "rb") as f:
            st.download_button(
                "Download original Excel worksheet",
                data=f,
                file_name=DATA_FILE.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
