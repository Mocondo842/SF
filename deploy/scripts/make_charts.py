"""Render the figures for the multi-channel rescaling run from real outputs only."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tifffile

PS_Z = 2.2418749916185416
PS_XY = 0.41774548302639974
NA, N1, N2 = 0.45, 1.0, 1.33


def lyakin_cap(n_sample, n_im, na):
    top = n_im + np.sqrt(n_im ** 2 - na ** 2)
    bottom = np.sqrt(4 * (n_sample ** 2 - n_im ** 2)
                     + (n_im + np.sqrt(n_im ** 2 - na ** 2)) ** 2)
    return 1.0 / (top / bottom)


def sf_universal(z, lam, n1=N1, n2=N2):
    """Uncapped scaling factor, evaluated on NOMINAL focal positions."""
    z = np.maximum(np.asarray(z, dtype=np.float64), 1e-9)
    m = np.sqrt(n2 ** 2 - n1 ** 2)
    delta = (lam / (4 * n1 * z)) if (n2 / n1) >= 1 else (-lam / (4 * n1 * z))
    return (n2 / n1) * (1 + delta) + (m / n1) * np.sqrt(delta * (2 + delta))


def sf_curve(z, lam, crit, na=NA, n1=N1, n2=N2):
    """Upstream semantics: cap with min() when n2 > n1, with max() when n2 < n1."""
    raw = sf_universal(z, lam, n1, n2)
    if crit == "None":
        return raw
    cap = lyakin_cap(n2, n1, na) if crit == "Lyakin" else (
        (n1 - np.sqrt(n1 ** 2 - na ** 2)) / (n2 - np.sqrt(n2 ** 2 - na ** 2)))
    return np.minimum(raw, cap) if (n2 / n1) > 1 else np.maximum(raw, cap)


def read_tif_mip(tif_path, size_c, layers):
    """Return one maximum projection per channel, read from a Z-major/C-interleaved TIFF."""
    with tifffile.TiffFile(tif_path) as tf:
        pages = tf.series[0].pages
        h, w = pages[0].shape
        mips = np.zeros((size_c, h, w), dtype=np.float32)
        for z in range(layers):
            for c in range(size_c):
                np.maximum(mips[c], pages[z * size_c + c].asarray(), out=mips[c])
    return mips


def read_tif_xz(tif_path, size_c, channel, layers, band=192):
    """Central Y-band averaged projection of one channel -> (Z, X) image."""
    with tifffile.TiffFile(tif_path) as tf:
        pages = tf.series[0].pages
        h, w = pages[0].shape
    out = np.empty((layers, w), dtype=np.float32)
    with tifffile.TiffFile(tif_path) as tf:
        pages = tf.series[0].pages
        for z in range(layers):
            plane = pages[z * size_c + channel].asarray()
            out[z] = plane[h // 2 - band // 2: h // 2 + band // 2, :].mean(axis=0)
    return out


def read_raw_xz(planes_dir, size_c, channel, size_z, w, h, band=192):
    out = np.empty((size_z, w), dtype=np.float32)
    for z in range(size_z):
        p = Path(planes_dir) / ("z%03d_c%d.raw" % (z, channel))
        plane = np.fromfile(p, dtype=np.uint16).reshape(h, w)
        out[z] = plane[h // 2 - band // 2: h // 2 + band // 2, :].mean(axis=0)
    return out


def chart_channels_mip(mips, names, out_png, layers):
    fig, axes = plt.subplots(1, len(mips), figsize=(4.2 * len(mips), 4.8))
    for c, mip in enumerate(mips):
        peak = float(np.percentile(mip, 99.5)) or 1.0
        axes[c].imshow(mip, cmap="magma", vmin=0, vmax=peak)
        axes[c].set_title("%s\nmax %d  p99.5 %.0f" % (names[c], int(mip.max()), peak), fontsize=9)
        axes[c].axis("off")
    fig.suptitle("Maximum projection per channel after 405-anchored rescaling (%d layers)" % layers)
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def chart_sf_curve(out_json, out_png):
    data = json.loads(Path(out_json).read_text(encoding="utf-8"))
    lam = data["params"]["lambda_um"]
    zmax = (data["input_shape_CZHW"][1] - 1) * data["params"]["ps_z_um"]
    z = np.linspace(0.05, max(zmax * 1.05, 5.0), 2000)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    for crit, color in (("Lyakin", "tab:red"), ("None", "tab:blue"), ("Loginov", "tab:green")):
        axes[0].plot(z, sf_curve(z, lam, crit), label="crit=%s" % crit, color=color)
    axes[0].axhline(lyakin_cap(N2, N1, NA), ls=":", color="k", lw=1,
                    label="Lyakin cap %.5f" % lyakin_cap(N2, N1, NA))
    axes[0].axvline(zmax, ls="--", color="0.4", lw=1, label="stack depth %.1f um" % zmax)
    axes[0].set_xlabel("nominal focal position (um)")
    axes[0].set_ylabel("scaling factor")
    axes[0].set_title("sf over the full depth range (lambda=%.3f um)" % lam)
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.3)

    for lam_i, color in ((0.429, "tab:purple"), (0.461, "tab:red"), (0.737, "tab:brown")):
        axes[1].plot(z, sf_curve(z, lam_i, "Lyakin"), color=color, label="lambda=%.3f um" % lam_i)
    axes[1].axvline(zmax, ls="--", color="0.4", lw=1)
    axes[1].set_xlim(0, zmax * 1.1)
    axes[1].set_xlabel("nominal focal position (um)")
    axes[1].set_ylabel("scaling factor (Lyakin)")
    axes[1].set_title("Wavelength dependence across the DAPI..Cy5 bands")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def chart_dapi_before_after_xz(before, after, out_png):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    axes[0].imshow(before, aspect="auto", cmap="magma")
    axes[0].set_title("before: %d raw Z planes, %.3f um step" % (before.shape[0], PS_Z))
    axes[0].set_xlabel("X pixel")
    axes[0].set_ylabel("plane index")
    axes[1].imshow(after, aspect="auto", cmap="magma")
    axes[1].set_title("after: %d rescaled layers on the AFP grid" % after.shape[0])
    axes[1].set_xlabel("X pixel")
    axes[1].set_ylabel("layer index")
    fig.suptitle("DAPI central XZ: 405-anchored depth-dependent rescaling (n1=1.0 -> n2=1.33)")
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def chart_multichannel_alignment(tif_path, size_c, layers, names, out_png, merge_json):
    merge = json.loads(Path(merge_json).read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    with tifffile.TiffFile(tif_path) as tf:
        pages = tf.series[0].pages
        for c in range(size_c):
            means = [float(pages[z * size_c + c].asarray().mean()) for z in range(layers)]
            ref = max(means) or 1.0
            axes[0].plot(range(layers), [m / ref for m in means], label=names[c])
    axes[0].set_xlabel("rescaled layer")
    axes[0].set_ylabel("mean intensity (normalised)")
    axes[0].set_title("All channels share one AFP grid (max |dgrid| = %.1e um)"
                      % merge["grid_max_abs_diff_um"])
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.3)

    cx = [merge["stats"]["ch%d" % c]["centroid_xy_um"][0] for c in range(size_c)]
    cy = [merge["stats"]["ch%d" % c]["centroid_xy_um"][1] for c in range(size_c)]
    frac = [merge["stats"]["ch%d" % c]["nonzero_fraction"] for c in range(size_c)]
    for c in range(size_c):
        axes[1].scatter(cx[c], cy[c], s=90, label="%s (%.1f%% nonzero)" % (names[c], frac[c]))
    axes[1].set_xlabel("intensity centroid X (um)")
    axes[1].set_ylabel("intensity centroid Y (um)")
    axes[1].set_title("Per-channel centroids - NOT an alignment metric (different structures)")
    axes[1].legend(fontsize=7)
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def chart_tilt(curve_json, out_png):
    data = json.loads(Path(curve_json).read_text(encoding="utf-8"))
    steps = data["per_step"]
    z = [s["z"] for s in steps]
    cx = [s["cum_dx_px"] for s in steps]
    cy = [s["cum_dy_px"] for s in steps]
    expected = data["expected_shift_px_if_10deg_uncompensated"]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(z, cx, label="cumulative dx = %.2f px" % data["total_dx_px"], color="tab:blue")
    ax.plot(z, cy, label="cumulative dy = %.2f px" % data["total_dy_px"], color="tab:orange")
    ax.axhline(expected, ls="--", color="tab:red", lw=1.2,
               label="%.1f px expected if -10 deg were uncompensated" % expected)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlabel("Z plane")
    ax.set_ylabel("cumulative lateral drift (px)")
    ax.set_title("Inter-plane drift measured %.3f deg; metadata dAngle = %.0f deg (scan-field, not sample tilt)"
                 % (data["angle_deg"], data.get("metadata_tilt_deg", -10.0)))
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True, help="directory with rescaled_zc_v2.tif etc.")
    ap.add_argument("--charts-dir", required=True)
    ap.add_argument("--planes-dir", required=True, help="raw planes for the before image")
    ap.add_argument("--size-c", type=int, default=4)
    ap.add_argument("--size-z", type=int, default=62)
    ap.add_argument("--layers", type=int, default=84)
    ap.add_argument("--size-xy", type=int, default=2048)
    ap.add_argument("--tilt-json", default=None)
    args = ap.parse_args(argv)

    out = Path(args.out_dir)
    charts = Path(args.charts_dir)
    charts.mkdir(parents=True, exist_ok=True)
    tif_path = out / "rescaled_zc_v2.tif"
    names = ["CH0 DAPI", "CH1 FITC", "CH2 TRITC", "CH3 Cy5"][: args.size_c]

    mips = read_tif_mip(tif_path, args.size_c, args.layers)
    chart_channels_mip(mips, names, charts / "chart_channels_mip.png", args.layers)
    del mips
    chart_sf_curve(out / "rescale_v2.json", charts / "chart_sf_curve.png")
    before = read_raw_xz(args.planes_dir, args.size_c, 0, args.size_z, args.size_xy, args.size_xy)
    after = read_tif_xz(tif_path, args.size_c, 0, args.layers)
    chart_dapi_before_after_xz(before, after, charts / "chart_dapi_before_after_xz.png")
    del before, after
    chart_multichannel_alignment(tif_path, args.size_c, args.layers, names,
                                 charts / "chart_multichannel_alignment.png",
                                 out / "merge_check.json")
    if args.tilt_json and Path(args.tilt_json).is_file():
        chart_tilt(args.tilt_json, charts / "chart_tilt_estimate.png")
    print("CHARTS_OK")


if __name__ == "__main__":
    main()
