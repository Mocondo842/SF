"""ImageSF full pipeline driver: raw planes -> BigTIFF -> depth-dependent rescale + charts."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import tifffile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PIXEL_TYPES = {0: "int8", 1: "uint8", 2: "int16", 3: "uint16", 4: "int32", 5: "uint32", 6: "float32", 7: "float64"}


def read_meta(path):
    kv = {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip()
    return kv


def load_planes(directory, w, h, count, dtype):
    arr = np.empty((count, h, w), dtype=dtype)
    for i in range(count):
        f = Path(directory) / ("slice_%04d.raw" % (i + 1))
        arr[i] = np.fromfile(f, dtype=dtype).reshape(h, w)
    return arr


def write_sf_params(path, name, p, shape, depth):
    path.write_text(
        "stack parameters (%s)\n\nX: %s nm\nY: %s nm\nZ: %s nm\n\n"
        "NA: %s\nn1: %s\nn2: %s\nlambda_0: %s um\ncrit: %s\n"
        "input shape: %s\noutput shape: %s\napparent depth: %.3f um\n" % (
            name, p["ps_xy_um"] * 1000, p["ps_xy_um"] * 1000, p["ps_z_um"] * 1000,
            p["NA"], p["n1"], p["n2"], p["lambda_um"], p["crit"],
            shape[0], shape[1], depth),
        encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--planes-dir", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--sf-dir", required=True)
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "charts").mkdir(exist_ok=True)

    t_start = time.time()
    meta = read_meta(args.meta)
    w = int(meta["sizeX"]); h = int(meta["sizeY"]); count = int(meta["imageCount"])
    dtype = np.dtype(PIXEL_TYPES[int(meta["pixelType"])])
    xy_um = float(meta.get("G.dCalibration", 0.418))
    z_um = float(meta.get("G.dZStep", 0.0)) or float(meta.get("G.dZAxisCalibration", 0.0))
    na_meta = float(meta.get("G.dObjectiveNA", 0.0))
    n1_meta = float(meta.get("G.dRefractIndex1", 0.0))
    n2_meta = float(meta.get("G.dRefractIndex2", 0.0))
    lam_meta = float(meta.get("G.ExWavelength", 0.0)) / 1000.0

    print("meta: W=%d H=%d Z=%d dtype=%s xy=%.4f um z=%.4f um NA=%.2f n1=%.2f n2=%.2f lam=%.3f um" % (w, h, count, dtype, xy_um, z_um, na_meta, n1_meta, n2_meta, lam_meta))
    if z_um <= 0:
        z_um = xy_um
        print("WARN: z step missing, fallback to %.4f um" % z_um)

    stack = load_planes(args.planes_dir, w, h, count, dtype)
    print("loaded stack %s min=%d max=%d (%.1fs)" % (stack.shape, stack.min(), stack.max(), time.time() - t_start))

    conv = out / "converted_full.tif"
    tifffile.imwrite(str(conv), stack, photometric="minisblack", bigtiff=True, metadata={"axes": "ZYX"})
    print("wrote %s (%.1f MB)" % (conv, conv.stat().st_size / 1e6))

    sys.path.insert(0, str(Path(args.sf_dir) / "rescaling_of_microscopy_data"))
    import utils

    runs = {}
    scen = [
        ("metadata", na_meta, n1_meta, n2_meta, lam_meta),
        ("fallback", 1.4, 1.51, 1.33, 0.51),
    ]
    results = {}
    for name, na, n1, n2, lam in scen:
        t0 = time.time()
        p = {"NA": na, "n1": n1, "n2": n2, "lambda_um": lam, "crit": "Lyakin", "ps_z_um": z_um, "ps_xy_um": xy_um}
        nfp = np.arange(count) * z_um
        if abs(n1 - n2) < 1e-9:
            # n1 == n2 -> scaling factor is identically 1; rescale_stack would divide by zero (all-NaN), so use the identity result
            res = stack
            afp_old = nfp.copy()
            afp_new = np.arange(0, (count - 1) * z_um, z_um)
            mode = "identity (n1 == n2 => sf == 1, no axial rescaling needed)"
        else:
            res, afp_new, afp_old, nfp = utils.rescale_stack(stack, na, n1, n2, lam, z_um)
            mode = "rescale_stack"
        nan_count = int(np.isnan(res).sum()) if res.dtype.kind == "f" else 0
        sf_series = np.divide(afp_old, nfp, out=np.ones_like(nfp), where=nfp > 0)
        runs[name] = {
            "mode": mode,
            "params": p,
            "in_shape": list(stack.shape),
            "out_shape": list(res.shape),
            "depth_in_um": round(float(afp_old[-1]), 2) if len(afp_old) else 0.0,
            "depth_out_um": round(float(afp_new[-1]), 2) if len(afp_new) else 0.0,
            "sf_min": round(float(sf_series[1:].min()), 4) if len(sf_series) > 1 else 1.0,
            "sf_max": round(float(sf_series[1:].max()), 4) if len(sf_series) > 1 else 1.0,
            "nan": nan_count,
            "mean": round(float(np.nanmean(res.astype(np.float32))), 3),
            "max": float(np.max(res)),
            "seconds": round(time.time() - t0, 1),
        }
        results[name] = res
        print("run %s (%s): in=%s out=%s sf=[%.4f, %.4f] depth %.2f->%.2f um nan=%d (%.1fs)" % (
            name, mode.split(" ")[0], stack.shape, res.shape, runs[name]["sf_min"], runs[name]["sf_max"],
            runs[name]["depth_in_um"], runs[name]["depth_out_um"], nan_count, runs[name]["seconds"]))

    # export the fallback (real-rescaling) result
    tifffile.imwrite(str(out / "rescaled_fallback_float32.tif"), results["fallback"].astype(np.float32),
                     photometric="minisblack", bigtiff=True, metadata={"axes": "ZYX"})
    utils.save_stack(results["fallback"], str(out) + "\\", "rescaled_fallback_8bit.tif", xy_um, xy_um, z_um)
    write_sf_params(out / "parameters.txt", "rescaled_fallback", runs["fallback"]["params"], results["fallback"].shape, runs["fallback"]["depth_out_um"])

    # export the identity result only as a small preview (identical data to converted_full.tif)
    tifffile.imwrite(str(out / "rescaled_metadata_identity_uint16.tif"), results["metadata"],
                     photometric="minisblack", bigtiff=True, metadata={"axes": "ZYX"})

    summary = {
        "source_nd2": "b3bupai  0.418um 2048 -10degree - Deconvolved 20 iterations, Type Richardson-Lucy.nd2",
        "bioformats": {k: meta.get(k) for k in ("format", "sizeX", "sizeY", "imageCount", "bitsPerPixel", "pixelType", "littleEndian")},
        "metadata_optics": {"NA": na_meta, "n1": n1_meta, "n2": n2_meta, "lambda_um": lam_meta, "xy_um": xy_um, "z_um": z_um,
                            "objective": meta.get("G.sObjective"), "magnification": meta.get("G.dMagnification"),
                            "stage_angle_deg": meta.get("G.dAngle")},
        "runs": runs,
        "total_seconds": round(time.time() - t_start, 1),
    }
    (out / "rescale_result.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    zmax = max(runs[k]["depth_in_um"] for k in runs)
    z = np.linspace(1e-3, zmax, 500)
    plt.figure(figsize=(7, 4.5))
    for name, na, n1, n2, lam in scen:
        sf = utils.scaling_factor_from_nfp(z, na, n1, n2, lam)
        plt.plot(z, sf, label="%s: NA %.2f n1 %.2f n2 %.2f l %.2f um" % (name, na, n1, n2, lam))
    plt.xlabel("nominal focal position z (um)")
    plt.ylabel("depth-dependent scaling factor")
    plt.title("SF scaling factor vs depth (Lyakin crit)")
    plt.legend(fontsize=8)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(out / "charts" / "chart_scaling_factor.png", dpi=130)
    plt.close()

    plt.figure(figsize=(10, 5))
    for i, (label, s) in enumerate([("original (248 z-slices)", stack),
                                    ("rescaled fallback (%d z-slices)" % results["fallback"].shape[0], results["fallback"])]):
        ax = plt.subplot(1, 2, i + 1)
        m = np.max(np.asarray(s, dtype=np.float32), axis=0)
        ax.imshow(m, cmap="gray", vmax=np.percentile(m, 99.5))
        ax.set_title(label, fontsize=9)
        ax.axis("off")
    plt.suptitle("XY maximum intensity projection", fontsize=10)
    plt.tight_layout()
    plt.savefig(out / "charts" / "chart_rescale_mip.png", dpi=130)
    plt.close()

    xz_idx = w // 2
    plt.figure(figsize=(10, 5))
    for i, (label, s) in enumerate([("original XZ", stack), ("rescaled XZ (fallback)", results["fallback"])]):
        ax = plt.subplot(1, 2, i + 1)
        sec = np.asarray(s, dtype=np.float32)[:, :, xz_idx]
        ax.imshow(sec, cmap="gray", aspect=z_um / xy_um, vmax=np.percentile(sec, 99.7))
        ax.set_title("%s (%d z-slices)" % (label, sec.shape[0]), fontsize=9)
        ax.set_xlabel("y (px)")
        ax.set_ylabel("z (slice)")
    plt.suptitle("Central XZ cross-section (aspect = z/xy voxel ratio %.2f)" % (z_um / xy_um), fontsize=10)
    plt.tight_layout()
    plt.savefig(out / "charts" / "chart_rescale_xz.png", dpi=130)
    plt.close()

    print("RESULT_OK charts=%d total=%.1fs" % (len(list((out / "charts").glob("*.png")), ), 0.0) if False else "RESULT_OK charts=%d total=%.1fs" % (len(list((out / "charts").glob("*.png"))), time.time() - t_start))


if __name__ == "__main__":
    main()
