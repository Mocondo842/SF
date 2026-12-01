"""Channel-aware depth-dependent rescaling for multi-channel ND2 plane dumps.

The anchor channel (default 0, the 405/DAPI channel) is rescaled first and its
AFP grid becomes the shared grid. Every other channel is pushed through the SAME
upstream ``rescale_stack`` call and its AFP grid is asserted identical, so all
channels end up on one grid and merge without axial-length or sub-voxel mismatch.

Usage (inside the SF venv):
    python rescale_channels.py --planes-dir D:/data/in/planes_zc --sf-dir D:/SF
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import tifffile

DTYPE = np.uint16


def import_utils(sf_dir):
    if sf_dir:
        sys.path.insert(0, str(Path(sf_dir).resolve()))
    import matplotlib

    matplotlib.use("Agg")
    import rescaling_of_microscopy_data.utils as utils

    return utils


def plane_path(planes_dir, z, c, size_c):
    p = Path(planes_dir) / ("z%03d_c%d.raw" % (z, c))
    if p.is_file():
        return p
    legacy = Path(planes_dir) / ("slice_%04d.raw" % (z * size_c + c + 1))
    if legacy.is_file():
        return legacy
    raise FileNotFoundError("missing plane z=%d c=%d under %s" % (z, c, planes_dir))


def load_channel(planes_dir, size_c, size_z, c, w, h):
    stack = np.empty((size_z, h, w), dtype=DTYPE)
    for z in range(size_z):
        stack[z] = np.fromfile(plane_path(planes_dir, z, c, size_c), dtype=DTYPE).reshape(h, w)
    return stack


def channel_stats(stack, ps_xy):
    whole = stack.astype(np.float64)
    ys = np.arange(stack.shape[1], dtype=np.float64)
    xs = np.arange(stack.shape[2], dtype=np.float64)
    col = whole.sum(axis=(0, 2))
    row = whole.sum(axis=(0, 1))
    cy = float((col * ys).sum() / max(col.sum(), 1e-9))
    cx = float((row * xs).sum() / max(row.sum(), 1e-9))
    return {
        "mean": float(whole.mean()),
        "max": float(whole.max()),
        "nonzero_fraction": float((whole > 0).mean()) * 100.0,
        "centroid_xy_um": [cx * ps_xy, cy * ps_xy],
        "per_z_mean": [float(p.mean()) for p in whole],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--planes-dir", required=True)
    ap.add_argument("--sf-dir", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size-c", type=int, default=4)
    ap.add_argument("--size-z", type=int, default=62)
    ap.add_argument("--size-xy", type=int, default=2048)
    ap.add_argument("--anchor", type=int, default=0)
    ap.add_argument("--NA", type=float, default=0.45)
    ap.add_argument("--n1", type=float, default=1.0)
    ap.add_argument("--n2", type=float, default=1.33)
    ap.add_argument("--lam", type=float, default=0.461)
    ap.add_argument("--crit", default="Lyakin", choices=["Lyakin", "Loginov", "None"])
    ap.add_argument("--ps-z", type=float, default=2.2418749916185416)
    ap.add_argument("--ps-xy", type=float, default=0.41774548302639974)
    ap.add_argument("--tilt", default="auto")
    args = ap.parse_args(argv)

    t0 = time.time()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    utils = import_utils(args.sf_dir)
    here = str(Path(__file__).resolve().parent)
    sys.path.insert(0, here)

    w = h = args.size_xy
    plane_bytes = w * h * np.dtype(DTYPE).itemsize
    probe = plane_path(args.planes_dir, 0, args.anchor, args.size_c)
    if probe.stat().st_size != plane_bytes:
        raise SystemExit("plane %s is %d bytes, expected %d" % (probe.name, probe.stat().st_size, plane_bytes))

    import tilt as tilt_mod

    tilt_deg = 0.0
    tilt_note = "explicitly disabled"
    req = str(args.tilt).strip().lower()
    if req == "auto":
        est = tilt_mod.drift_scan(args.planes_dir, args.size_c, args.size_z, args.anchor, w, h,
                                   do_focus_map=False)
        tilt_note = "auto: inter-plane drift %.3f deg (dx=%.2f px dy=%.2f px over %d steps)" % (
            est["angle_deg"], est["total_dx_px"], est["total_dy_px"], est["steps"])
        if abs(est["angle_deg"]) >= 0.2:
            tilt_deg = est["angle_deg"]
        else:
            tilt_note += "; below 0.2 deg -> identity"
    elif req not in ("0", "0.0", "off"):
        tilt_deg = float(req)
        tilt_note = "explicit %.3f deg" % tilt_deg

    order = [args.anchor] + [c for c in range(args.size_c) if c != args.anchor]
    grids = {}
    stats = {}
    mm = None
    mm_path = out / "_stack_zc_uint16.bin"
    layers = 0
    try:
        for c in order:
            t_c = time.time()
            stack = load_channel(args.planes_dir, args.size_c, args.size_z, c, w, h)
            stats["ch%d" % c] = channel_stats(stack, args.ps_xy)
            work = stack.astype(np.float64)
            del stack
            if tilt_deg:
                work = tilt_mod.apply_tilt(work, tilt_deg, axis=2)
            res, afp_new, afp_old, nfp = utils.rescale_stack(
                work, args.NA, args.n1, args.n2, args.lam, args.ps_z, crit=args.crit)
            del work
            grid = np.asarray(afp_new, dtype=np.float64).ravel()
            if res.shape[0] != grid.shape[0]:
                raise SystemExit("ch%d: %d layers vs %d grid points" % (c, res.shape[0], grid.shape[0]))
            if mm is None:
                layers = int(grid.shape[0])
                mm = np.memmap(mm_path, dtype=DTYPE, mode="w+", shape=(layers, args.size_c, h, w))
            elif grid.shape[0] != layers:
                raise SystemExit("ch%d has %d layers, anchor has %d" % (c, grid.shape[0], layers))
            grids[c] = grid
            mm[:, c] = np.clip(np.rint(res), 0, 65535).astype(DTYPE)
            mm.flush()
            del res
            print("channel %d -> %d layers in %.1fs" % (c, layers, time.time() - t_c), flush=True)

        ref = grids[args.anchor]
        for c in range(args.size_c):
            if grids[c].shape[0] != layers:
                raise SystemExit("ch%d grid length %d != %d" % (c, grids[c].shape[0], layers))
            d = float(np.abs(grids[c] - ref).max())
            if d > 1e-9:
                raise SystemExit("ch%d AFP grid differs from anchor: max |d| = %.3e um" % (c, d))

        out_tif = out / "rescaled_zc_v2.tif"
        with tifffile.TiffWriter(out_tif, bigtiff=True) as tw:
            tw.write(mm, photometric="minisblack", metadata={"axes": "ZCYX"})
        del mm
        mm = None
        mm_path.unlink()

        for c in range(args.size_c):
            arr = np.empty((layers, h, w), dtype=np.float32)
            with tifffile.TiffFile(out_tif) as tf:
                pages = tf.series[0].pages
                for z in range(layers):
                    arr[z] = pages[z].asarray()[c]
            tifffile.imwrite(out / ("rescaled_ch%d_float32.tif" % c), arr, bigtiff=True)
            del arr
    finally:
        if mm is not None:
            del mm
        if mm_path.exists():
            mm_path.unlink()

    ref_tail = float(ref[-1])
    nfp = np.arange(args.size_z, dtype=np.float64) * args.ps_z
    nfp[0] = 1e-9
    sfs = np.asarray(utils.scaling_factor_from_nfp(
        nfp, args.NA, args.n1, args.n2, args.lam, crit=args.crit)).ravel()
    (out / "parameters.txt").write_text(
        "stack parameters (multi-channel, anchor channel %d, v2)\n\n"
        "X: %.6f nm\nY: %.6f nm\nZ: %.6f nm\n\n"
        "NA: %s\nn1: %s\nn2: %s\nlambda_0: %s um\ncrit: %s\n"
        "input z-slices: %d\noutput z-slices: %d\nchannels: %d\n"
        "XY size: %d x %d\napparent depth (input): %.3f um\nAFP end: %.4f um\n"
        % (args.anchor, args.ps_xy * 1000, args.ps_xy * 1000, args.ps_z * 1000,
           args.NA, args.n1, args.n2, args.lam, args.crit, args.size_z, layers,
           args.size_c, w, h, (args.size_z - 1) * args.ps_z, ref_tail),
        encoding="utf-8")

    result = {
        "version": 2,
        "anchor_channel": args.anchor,
        "tiff_page_order": "Z-major then channel (page index = z*sizeC + c)",
        "input_shape_CZHW": [args.size_c, args.size_z, h, w],
        "output_shape_ZCHW": [layers, args.size_c, h, w],
        "params": {"NA": args.NA, "n1": args.n1, "n2": args.n2,
                   "lambda_um": args.lam, "crit": args.crit,
                   "ps_z_um": args.ps_z, "ps_xy_um": args.ps_xy},
        "afp_grid_um": ref.tolist(),
        "afp_end_um": ref_tail,
        "layer_ratio": round(float(layers) / float(args.size_z), 6),
        "sf_at_layer1": float(sfs[1]) if layers > 1 else None,
        "sf_min": float(sfs[1:].min()) if layers > 1 else None,
        "sf_max": float(sfs[1:].max()) if layers > 1 else None,
        "tilt": {"request": args.tilt, "applied_deg": tilt_deg, "note": tilt_note},
        "seconds": round(time.time() - t0, 1),
    }
    (out / "rescale_v2.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    merge = {
        "grid_identical": True,
        "grid_max_abs_diff_um": float(max(np.abs(grids[c] - ref).max() for c in range(args.size_c))),
        "layers": layers,
        "channels": args.size_c,
        "shape_per_channel": [layers, h, w],
        "cross_channel_correlation": "not measurable: the four channels carry different structures",
        "stats": {("ch%d" % c): {"mean": stats["ch%d" % c]["mean"],
                                 "max": stats["ch%d" % c]["max"],
                                 "nonzero_fraction": stats["ch%d" % c]["nonzero_fraction"],
                                 "centroid_xy_um": stats["ch%d" % c]["centroid_xy_um"]}
                  for c in range(args.size_c)},
    }
    (out / "merge_check.json").write_text(json.dumps(merge, indent=2), encoding="utf-8")
    np.save(out / "per_z_mean.npy", np.array([stats["ch%d" % c]["per_z_mean"] for c in range(args.size_c)]))
    print("WROTE", out_tif, out_tif.stat().st_size, "bytes", flush=True)
    print("DONE %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
