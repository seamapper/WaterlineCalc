"""Shared matplotlib figure for waterline results."""

from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure

from waterline.calculator import WaterlineResult


def make_waterline_figure(result: WaterlineResult, *, figsize=(7.0, 3.8)) -> Figure | None:
    """Build draft-profile plot; returns None if result is incomplete."""
    if result.error or result.waterline_sis is None:
        return None

    fig = Figure(figsize=figsize)
    ax = fig.subplots()

    xs = [result.stern_x_from_origin, result.bow_x_from_origin]
    zs = [result.stern_z_down_from_origin, result.bow_z_down_from_origin]

    ax.scatter(xs, zs, color="#4a86e8", s=80, zorder=3, label="Draft readings")
    ax.scatter(
        [0],
        [result.waterline_sis],
        color="#ff0000",
        s=120,
        zorder=4,
        label="Waterline (SIS) at origin",
    )

    if xs[0] != xs[1]:
        x_line = np.linspace(min(xs + [0]), max(xs + [0]), 50)
        z_line = np.interp(x_line, xs, zs)
        ax.plot(x_line, z_line, color="#4a86e8", alpha=0.5, linestyle="--")

    ax.axhline(result.waterline_sis, color="#ff0000", alpha=0.25, linestyle=":")
    ax.axvline(0, color="gray", alpha=0.3, linestyle="-")
    ax.set_xlabel("X (m, +FWD from mapping system origin)")
    ax.set_ylabel("Z (m, +DOWN from origin)")
    ax.invert_yaxis()
    ax.set_title("Waterline in mapping system reference frame")
    ax.legend(loc="best")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig
