# SF deployment report

Host: Windows 11 Pro (`DESKTOP-<TARGET>`), reached over WinRM HTTPS 5986 + NTLM.
Project root: `<IMG>` = `C:\Users\<LAB_USER>\APP\ImageSF`.

| round | when | scope |
| --- | --- | --- |
| R1 | first deployment | tooling, venv, Dash/Voila, PSF-Extractor, `psf_extra` shim |
| R2 | ND2 test | directory reorganisation, ND2 -> TIFF, single-channel rescaling, charts |
| **R3** | **this round** | **fork sync, multi-channel plane dump, 405-DAPI rescaling, tilt diagnostics** |

## R1 - deployment

| step | result | evidence |
| --- | --- | --- |
| file transfer | pass | SHA256 of 3 files matched the control side |
| toolchain | pass (winget unusable) | git 2.56.1.windows.2, Python 3.11.9, pip 24.0 via official installers |
| venv + deps | pass | `sys.prefix` correct; pip/deps/psf all exit 0 |
| psf_extra shim | pass after one fix | `get_Daans_special_cmap`, `load_stack` importable, `utils` exports = 18 |
| services | pass | 8050 / 8866 / `_dash-layout` / `_dash-dependencies` all HTTP 200 |

## R2 - ND2 test (superseded in part)

| step | result |
| --- | --- |
| directory reorganisation | pass (`.venv` rebuilt in place, not moved) |
| ND2 -> planes | pass, **but plane naming lost the channel index** |
| rescaling | pass technically, **wrong data model** (see below) |
| charts + docs | pass |

**Superseded by R3:** R2 treated the 248 planes as a 248-deep Z stack and produced
`converted_full.tif` plus `rescaled_fallback_*` from that assumption. The file is actually
62 Z x 4 C. The R2 outputs are kept under `data\out\` as history and are marked
**superseded**; they must not be used for analysis.

## R3 - multi-channel correction (this round)

### R3-1 Fork and patches

Fork `Mocondo842/SF` (parent `hoogenboom-group/SF`, CC-BY-4.0) fast-forwarded from upstream
`0646583`. Three upstream defects fixed as separate commits plus an additive `deploy/` subtree;
no microscopy data committed (`.gitignore` covers `*.nd2`, `*.tif`, `*.raw`, `*.bin`, `*.npy`).

### R3-2 Plane dump v2

`Nd2Dump.java` v2 compiled with the Fiji-bundled JDK (`zulu21`), then run against the source
ND2:

| check | expected | measured |
| --- | --- | --- |
| `sizeC / sizeZ / sizeT` | 4 / 62 / 1 | 4 / 62 / 1 |
| plane files | 248 | 248 |
| total bytes | 2,080,374,784 | 2,080,374,784 |
| naming | `z000_c0.raw` ... `z061_c3.raw` | present |
| reader geometry | consistent with `imageCount` | `geometry_note = reader geometry` |

During bring-up the class failed twice; both causes and fixes are recorded in
`WINDOWS_DEPLOYMENT_GUIDE.md` section 8 (metadata store queried before `setId`, and an
`IMetadata` cast that is not guaranteed by `ImageReader`).

### R3-3 Tilt diagnosis

Phase correlation over 61 consecutive Z steps: cumulative drift **-0.065 px / +0.087 px**,
i.e. **-0.011 deg** - against the **57.7 px** that a real uncompensated -10 deg tilt would
produce. The metadata `dAngle` is a `GalvanoScanner` scan-field value. **Tilt correction is
therefore identity** (`applied_deg = 0.0`) and the plan's "correct the tilt" step became a
measurement plus a written conclusion.

### R3-4 405-DAPI rescaling (all channels on one grid)

| check | expected | measured |
| --- | --- | --- |
| layers per channel | 84 | 84 x 4 |
| AFP grid equality | identical | `grid_max_abs_diff_um = 0.0` |
| output shape | (84, 4, 2048, 2048) | (84, 4, 2048, 2048), axes `ZCYX` |
| output size | ~2.82 GB | 2,818,658,448 bytes, 336 pages |
| scaling factor | 1.3631777 | `sf_at_layer1 = 1.3631776771`, range 1.3617-1.3632 |
| runtime | < 2 min | 30.6 s |

The first write attempt produced **336 separate 2-D series** instead of one 4-D series;
fixed by writing the whole memmap in a single `TiffWriter.write(..., metadata={"axes":
"ZCYX"})` call and re-read to confirm `series_count = 1`.

### R3-5 Figures and regression

Five figures regenerated from the new run (`chart_channels_mip`, `chart_dapi_before_after_xz`,
`chart_tilt_estimate`, `chart_sf_curve`, `chart_multichannel_alignment`). Browsers and notebooks
were untouched, so the service check is a no-op regression:

| endpoint | status |
| --- | --- |
| `http://127.0.0.1:8050/` | 200 |
| `http://127.0.0.1:8050/_dash-layout` | 200 |
| `http://127.0.0.1:8050/_dash-dependencies` | 200 |
| `http://127.0.0.1:8866/` | 200 |

## Deviations from the plan (all forced by measurement)

1. **Tilt corrected -> tilt measured.** The plan expected a -10 deg shear; the data says 0 deg.
2. **`merge_check` redefined.** Inter-channel correlation peaks are 0.007-0.010 (noise), so
   "channel deviation <= 0.5 um" was replaced by the grid-equality assertion.
3. **Memory estimate corrected.** Four-channel float64 would be 11.3 GB, not 22 GB; the
   driver is channel-serial so peak stays near 2 GB.
4. **Channel 2 (TRITC) has no clear structure**; reported as-is instead of being blended into
   a "four-channel overlay" that would imply agreement that does not exist.

## Rollback

* Upstream patches: `git revert <sha>` on the three `fix(...)` commits; `deploy/` is additive
  and has no overlap with upstream paths.
* Data: `data\out\_superseded_v1\` retains the R2 products; `data\out\v2\` can be deleted and
  regenerated in ~31 s plus the ~1 min dump.
* Services: this round never stopped or restarted Dash/Voila; only HTTP checks were issued.
