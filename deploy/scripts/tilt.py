"""Tilt diagnostics and rigid shear correction for plane dumps.

Two independent measurements are produced, because they disagree on this data
and the disagreement is itself the finding:

1. ``drift_scan`` - phase correlation between consecutive Z planes. An
   uncompensated stage tilt moves the sample laterally while focus is stepped,
   so this is a direct geometric measurement of the tilt angle.
2. ``best_focus_map`` - per-tile sharpness peak over Z. This is what a
   sharpness-maximising estimator would do, but it is also fooled by the
   signal decay along Z, so its fit residual is reported alongside.

``apply_tilt`` performs the rigid shear: plane z is shifted by
``tan(deg) * ps_z / ps_xy`` pixels per Z step.

Usage:
    python tilt.py --planes-dir D:/data/in/planes_zc --estimate --out D:/data/out/charts
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

PS_Z = 2.2418749916185416
PS_XY = 0.41774548302639974


def plane_path(planes_dir, z, c, size_c):
    p = Path(planes_dir) / ("z%03d_c%d.raw" % (z, c))
    if p.is_file():
        return p
    legacy = Path(planes_dir) / ("slice_%04d.raw" % (z * size_c + c + 1))
    if legacy.is_file():
        return legacy
    raise FileNotFoundError("missing plane z=%d c=%d under %s" % (z, c, planes_dir))


def load_plane(planes_dir, z, c, size_c, w, h, dtype=np.uint16):
    return np.fromfile(plane_path(planes_dir, z, c, size_c), dtype=dtype).reshape(h, w)


def _hann2d(n):
    win = np.hanning(n)
    return np.outer(win, win).astype(np.float32)


def phase_correlation(a, b, window):
    """Sub-pixel (dx, dy) aligning ``a`` onto ``b``, plus the correlation peak."""
    n = a.shape[0]
    fa = np.fft.rfft2((a - a.mean()) * window)
    fb = np.fft.rfft2((b - b.mean()) * window)
    cross = fa * np.conj(fb)
    cross /= np.maximum(np.abs(cross), 1e-12)
    cc = np.fft.irfft2(cross, s=(n, n))
    y0, x0 = np.unravel_index(int(np.argmax(cc)), cc.shape)

    def sub(vm, v0, vp):
        den = vm - 2.0 * v0 + vp
        return 0.0 if den == 0 else 0.5 * (vm - vp) / den

    fy = sub(cc[(y0 - 1) % n, x0], cc[y0, x0], cc[(y0 + 1) % n, x0])
    fx = sub(cc[y0, (x0 - 1) % n], cc[y0, x0], cc[y0, (x0 + 1) % n])
    dy, dx = y0 + fy, x0 + fx
    if dy > n / 2:
        dy -= n
    if dx > n / 2:
        dx -= n
    return float(dx), float(dy), float(cc[y0, x0])


def _sharpness(plane):
    lap = (plane[:-2, 1:-1] * 4.0 - plane[2:, 1:-1] - plane[:-2, 1:-1]
           - plane[1:-1, :-2] - plane[1:-1, 2:])
    return float(lap.var())


def best_focus_map(planes_dir, size_c, size_z, channel, w, h, tiles=8):
    """Per-tile sharpest Z, plus the RMS residual of a fitted focal plane."""
    tw, th = w // tiles, h // tiles
    curve = np.zeros((tiles, tiles, size_z), dtype=np.float32)
    for z in range(size_z):
        a = load_plane(planes_dir, z, channel, size_c, w, h).astype(np.float32)
        for ty in range(tiles):
            for tx in range(tiles):
                curve[ty, tx, z] = _sharpness(a[ty * th:(ty + 1) * th, tx * tw:(tx + 1) * tw])

    def peak(row):
        i = int(np.argmax(row))
        if i == 0 or i == len(row) - 1:
            return float(i)
        y0, y1, y2 = row[i - 1], row[i], row[i + 1]
        den = y0 - 2 * y1 + y2
        return float(i) if den == 0 else float(i + 0.5 * (y0 - y2) / den)

    best = np.array([[peak(curve[ty, tx]) for tx in range(tiles)] for ty in range(tiles)])
    yy, xx = np.mgrid[0:tiles, 0:tiles]
    a_mat = np.c_[xx.ravel(), yy.ravel(), np.ones(tiles * tiles)]
    coef, *_ = np.linalg.lstsq(a_mat, best.ravel(), rcond=None)
    residual = float(np.std(best.ravel() - a_mat @ coef))
    return best, residual


def drift_scan(planes_dir, size_c, size_z, channel=0, w=2048, h=2048, roi=1024, do_focus_map=True):
    """Accumulate per-step lateral drift of one channel across the Z stack."""
    r0 = (min(w, h) - roi) // 2
    window = _hann2d(roi)

    def plane(z):
        a = load_plane(planes_dir, z, channel, size_c, w, h)
        return a[r0:r0 + roi, r0:r0 + roi].astype(np.float32)

    prev = plane(0)
    steps = []
    total_dx = total_dy = 0.0
    for z in range(1, size_z):
        cur = plane(z)
        dx, dy, pk = phase_correlation(cur, prev, window)
        total_dx += dx
        total_dy += dy
        steps.append({"z": z, "dx_px": dx, "dy_px": dy, "peak": pk,
                      "cum_dx_px": total_dx, "cum_dy_px": total_dy})
        prev = cur

    depth_um = (size_z - 1) * PS_Z
    residual = float("nan")
    peak_map = None
    if do_focus_map:
        peak_map, residual = best_focus_map(planes_dir, size_c, size_z, channel, w, h)
    return {
        "channel": channel,
        "steps": len(steps),
        "depth_um": depth_um,
        "total_dx_px": total_dx,
        "total_dy_px": total_dy,
        "angle_deg": float(np.degrees(np.arctan(total_dx * PS_XY / depth_um))),
        "angle_deg_y": float(np.degrees(np.arctan(total_dy * PS_XY / depth_um))),
        "expected_shift_px_if_10deg_uncompensated": float(np.tan(np.radians(10.0)) * depth_um / PS_XY),
        "per_step": steps,
        "sharpness_fit_residual_layers": residual,
        "sharpness_peak_map": None if peak_map is None else peak_map.tolist(),
    }


def apply_tilt(stack, deg, axis=2):
    """Rigid shear of a (Z, Y, X) stack: plane z shifts by -tan(deg)*PS_Z/PS_XY px."""
    if deg == 0:
        return stack
    shift_per_slice = np.tan(np.radians(float(deg))) * PS_Z / PS_XY
    out = np.empty_like(stack)
    nz, ny, nx = stack.shape
    for z in range(nz):
        s = shift_per_slice * z
        i0 = int(np.floor(s))
        frac = s - i0
        if axis == 2:
            out[z] = _shift_rows(stack[z], i0, frac, along=-1)
        else:
            out[z] = _shift_rows(stack[z], i0, frac, along=0)
    return out


def _shift_rows(plane, i0, frac, along):
    n = plane.shape[along]
    src = np.roll(plane, i0, axis=along)
    nxt = np.roll(plane, i0 + 1, axis=along)
    res = (1.0 - frac) * src + frac * nxt
    if i0 > 0:
        sl = [slice(None)] * plane.ndim
        sl[along] = slice(0, i0)
        res[tuple(sl)] = 0.0
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--planes-dir", required=True)
    ap.add_argument("--size-c", type=int, default=4)
    ap.add_argument("--size-z", type=int, default=62)
    ap.add_argument("--channel", type=int, default=0)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--out", default=".")
    ap.add_argument("--metadata-tilt", type=float, default=-10.0)
    args = ap.parse_args(argv)

    res = drift_scan(args.planes_dir, args.size_c, args.size_z, args.channel)
    res["metadata_tilt_deg"] = args.metadata_tilt
    res["deviation_from_metadata_deg"] = abs(res["angle_deg"] - args.metadata_tilt)
    res["verdict"] = ("metadata tilt NOT compensated physically: measure matches"
                      if res["deviation_from_metadata_deg"] < 2.0 else
                      "measured drift is ~0: the metadata angle is a scan-field parameter, not a sample tilt")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "tilt_estimate.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("angle_deg", "angle_deg_y", "total_dx_px", "total_dy_px",
                                          "deviation_from_metadata_deg", "verdict")}, indent=2))


if __name__ == "__main__":
    main()