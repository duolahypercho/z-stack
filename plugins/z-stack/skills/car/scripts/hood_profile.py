"""Measure the closed, world-space top skin of a hood, in metres (Z up)."""

import numpy as np


def check_hood(obj, columns, start, *, forward=(0, -1), max_slope=20, max_turn=6):
    """Check every longitudinal line of a row-major rectangular control grid.

    columns counts vertices across one row. start is the forward coordinate
    where the descent starts. The two limits are styling choices in degrees.
    Exclude underside, bevel returns and other panels from the input mesh.
    """
    axis = np.asarray(forward, dtype=float)
    if axis.shape != (2,) or not np.isfinite(axis).all() or not np.linalg.norm(axis):
        raise ValueError("forward must be a finite, nonzero XY vector")
    if columns < 2 or len(obj.data.vertices) % columns:
        raise ValueError("Supply the vertex count across one complete hood row")
    points = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
    if points.size == 0 or not np.isfinite(points).all():
        raise ValueError("Expected finite hood vertices")
    skin = points.reshape(-1, columns, 3)
    reach = skin[:, :, :2] @ (axis / np.linalg.norm(axis))
    peaks = []
    turns = []
    for col in range(columns):
        r, z = reach[:, col], skin[:, col, 2]
        if r[-1] < r[0]:
            r, z = r[::-1], z[::-1]
        if np.any(np.diff(r) <= 0) or not r[0] <= start <= r[-1] - 0.20:
            raise ValueError(f"Check grid order, axis or start at column {col}")
        active = r > start
        x = np.r_[start, r[active]]
        y = np.r_[np.interp(start, r, z), z[active]]
        grades = np.degrees(np.arctan(-np.diff(y) / np.diff(x)))
        k = np.argmax(np.abs(grades))
        peaks.append((abs(float(grades[k])), col, float(x[k])))
        # Include the very last 100 mm at the grille even for fractional spans.
        stations = np.r_[np.arange(start + 0.10, x[-1] - 0.10, 0.01), x[-1] - 0.10]
        left, middle, right = [np.interp(stations + d, x, y) for d in (-0.1, 0, 0.1)]
        a = np.degrees(np.arctan((left - middle) / 0.10))
        b = np.degrees(np.arctan((middle - right) / 0.10))
        if min(a.min(), b.min()) <= 0:
            raise ValueError(f"Flat or rising 100 mm span at column {col}")
        change = np.abs(a - b)
        j = np.argmax(change)
        turns.append((float(change[j]), col, float(stations[j])))
    slope, turn = max(peaks), max(turns)
    print(f"{obj.name}, {columns} columns. Peak slope {slope[0]:.2f} degrees "
          f"at column {slope[1]}, {slope[2]:.3f} m. Peak turn {turn[0]:.2f} "
          f"degrees at column {turn[1]}, {turn[2]:.3f} m.", flush=True)
    if slope[0] >= max_slope or turn[0] >= max_turn:
        raise ValueError("Hood exceeds the chosen slope or turn limit")
    return slope, turn
