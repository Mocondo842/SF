# ND2 test report v2 - multi-channel, 405-DAPI-anchored rescaling

Run: on the Windows analysis host (`<TARGET_HOST>`), via WinRM HTTPS 5986 + NTLM.
Target paths are written as `<IMG>` = `C:\Users\<LAB_USER>\APP\ImageSF`.

> **v1 conclusion withdrawn.** An earlier report of this workspace treated the file as a
> **248-plane single-channel Z stack** and ran depth-dependent rescaling on all 248 planes.
> That was wrong: the acquisition is **62 Z x 4 channels = 248 planes**, plane order is
> **channel-fastest** (`index = c + 4*z`), and the correct rescaling target is the
> **405 / DAPI channel**. All v1 numbers (248 -> 216 layers, sf 0.7249-0.8724) are void.
> Evidence for the correction is in section 2.

## 1. Object and true metadata

| item | value | source |
| --- | --- | --- |
| file | `b3bupai  0.418um 2048 -10degree - Deconvolved 20 iterations, Type Richardson-Lucy.nd2` | `data\in\` |
| size | 2,081,005,568 bytes (1984.6 MiB) | file system + `source_bytes` |
| container | Nikon ND2, read by Bio-Formats 8.5.0 | `logs\nd2_channels.txt` |
| sizeX / sizeY | 2048 x 2048 | same |
| **sizeC / sizeZ / sizeT** | **4 / 62 / 1** | same (`imageCount=248`, `dimensionOrder=XYCZT`) |
| pixel type | uint16, little endian, not RGB, not interleaved | same |
| XY pixel | 0.417745 um | `G.dCalibration` |
| Z step | 2.241875 um | `G.dZStep`, `G.dZAxisCalibration` |
| objective | `PLAN APO lambdaD 10x OFN25 DIC N1`, NA 0.45 | `G.sObjective`, `G.dObjectiveNA` |
| immersion | `G.dRefractIndex1 = 1.0`, `G.dRefractIndex2 = 1.0` (dry, as recorded) | metadata |
| stage angle | `dAngle = -10.0` inside the `GalvanoScanner` configuration block | `G.Configuration #1` |
| channels | `DAPI, FITC (Fluorescein Isothiocyanate), TRITC, Cy5` in that order | `sFluorescentDye` |
| emission bands | 429-474, 505-548, 571-602, 662-737 nm | `vectEmissionsFrom0..3` / `vectEmissionsTo0..3` |

### 1.1 Optics used for the rescaling (user-confirmed)

Sample in a 0.17 mm glass-bottom dish, medium water n2 = 1.33; air between objective
and dish, n1 = 1.0; the objective is already corrected for the 0.17 mm glass. The
rescaling anchor is the DAPI emission band, taken at lambda_0 = **0.461 um** (centre of
429-474 nm). NA 0.45, XY 0.417745 um, Z 2.241875 um.

## 2. Evidence that the stack is 62 Z x 4 C (not 248 Z)

Three independent checks, all from the real data:

1. **Metadata Z positions.** `S.Z position for position, plane #NNN` is present for all
   248 planes but resolves to only **62 distinct values**, each occurring exactly **4 times**.
2. **Adjacency correlation.** Taking every 4th plane (stride 4) as one series and
   correlating neighbours gives a mean correlation of **0.987 / 0.965 / 0.917 / 0.971**
   for the four stride classes (minimum 0.870). Splitting the file into four consecutive
   blocks of 62 planes instead gives **0.125 / 0.178 / 0.255 / 0.125** (minimum -0.039).
   Only the stride-4 grouping is a Z stack.
3. **Per-plane intensity pattern.** Plane means repeat with period 4 (for example
   `7.13, 16.30, 0.44, 1.59, 7.09, 17.21, 0.46, 1.64, ...`): four interleaved channels with
   very different brightness, not one monotone Z sequence.

**Channel identity.** `sFluorescentDye` lists the four dyes in acquisition order
(`DAPI, FITC, TRITC, Cy5`) and `vectEmissionsFrom0 = [429, 505, 571, 662]` starts with the
DAPI band, so **channel 0 is the 405 / DAPI channel**. This is the rescaling anchor.

**Caveat on the Z metadata.** The recorded Z position is not clean enough to sort planes:
its run-length encoding contains `x1` and `x3` fragments between planes about #52-#140
(the sequence even steps back to 4743 um at plane #60). Plane indexing therefore relies on
the documented Bio-Formats order (`index = c + sizeC*z`) plus the stride-4 correlation,
never on the Z metadata values.

## 3. Plane dump (Nd2Dump v2)

`scripts/Nd2Dump.java` v2 writes `z%03d_c%d.raw` instead of `slice_%04d.raw`, so the channel
index can never be lost again, and records `sizeC/sizeZ/sizeT/dimensionOrder` plus the
per-channel name and emission wavelength.

| check | expected | measured |
| --- | --- | --- |
| plane files | 248 | 248 |
| bytes | 248 x 8,388,608 = 2,080,374,784 | 2,080,374,784 |
| `z000_c0.raw` ... `z061_c3.raw` | present | present |
| files per channel | 62 | 62 (`_c0` and `_c3` counted) |
| reader geometry | sizeC 4, sizeZ 62, sizeT 1 | identical, `geometry_note = reader geometry` |

## 4. Tilt: the -10 deg in the metadata is NOT an uncompensated sample tilt

This is the second correction to the earlier plan, which assumed the -10 deg stage angle
had to be undone by a rigid shear.

**Direct geometric measurement.** Phase correlation between consecutive Z planes of the
DAPI channel (1024 x 1024 central ROI, Hann window, sub-pixel peak fit) over 61 steps:

| quantity | value |
| --- | --- |
| cumulative dx | **-0.065 px** |
| cumulative dy | **+0.087 px** |
| implied tilt | **-0.011 deg** (x), 0.015 deg (y) |
| shift expected if -10 deg were uncompensated | **57.7 px** (136.75 um x tan 10 deg / 0.4177 um) |

A 57.7 px drift would be impossible to miss; the measurement is three orders of magnitude
smaller. **No tilt correction is applied** (`applied_deg = 0.0`).

**Why a sharpness-based estimator is not trustworthy here.** The 8x8 tile "sharpest Z"
map is scattered over the whole 0-61 range with a plane-fit residual of **22.2 layers**, and
an 8-strip variant returns -5.08 deg (Y) and +6.24 deg (X) for the same channel - mutually
contradictory. The per-plane mean intensity also decays from 7.12 to 4.54 along Z, so any
sharpness metric is partly tracking signal loss, not focus. `tilt.py` reports the
phase-correlation result as the measurement and the sharpness residual as a caveat.

`dAngle = -10` sits inside the `GalvanoScanner` configuration block, i.e. it is a
**scan-field** parameter that was already applied during acquisition.

## 5. 405-DAPI-anchored rescaling

Command:

```
python scripts\rescale_channels.py --planes-dir <IMG>\data\in\planes_zc --sf-dir <IMG>\SF \
    --out <IMG>\data\out\v2 --size-c 4 --size-z 62 --anchor 0 \
    --NA 0.45 --n1 1.0 --n2 1.33 --lam 0.461 --crit Lyakin --tilt auto
```

| quantity | value |
| --- | --- |
| input | 4 channels x 62 Z x 2048 x 2048 uint16 |
| output | **84 layers x 4 channels x 2048 x 2048 uint16** |
| scaling factor | **1.3631777**, constant over the whole stack |
| AFP grid end | **186.0756 um** |
| layer ratio | 84 / 62 = **1.354839** |
| AFP grid difference between channels | **0.0 um** (element-wise identical) |
| runtime | 30.6 s for all four channels (5.4 s per channel) |
| output file | `rescaled_zc_v2.tif`, 2,818,658,448 bytes, 336 pages, axes **ZCYX** |

The scaling factor is a constant because the Lyakin cap dominates over the entire depth
range: the uncapped curve only crosses 1.3631777 at 170.2 um (lambda 0.461 um), while the
stack is 136.75 um deep. It is therefore correct that every layer is interpolated with the
same weights - and that is exactly why one mapping can serve all channels.

For reference only: the uncapped (`crit=None`) curve runs from about 1.68 at the surface to
1.37 at the bottom; it is *not* used, because capping is the upstream default and physically
motivated.

### 5.1 Why 84 layers and not 62 x 1.3632 = 84.5

`rescale_stack` builds the new grid as `np.arange(0, afp_end, ps_z)` with
`afp_end = 61 x ps_z x sf = 186.4205 um`, which yields **84** samples whose last value is
**186.0756 um** (`rescale_v2.json`, `afp_end_um`). The realised ratio is therefore 1.354839,
slightly below the naive 1.3632; the grid is closed on the low side by construction of
`arange`. Both numbers appear in this report on purpose: 1.3632 is the *scaling factor*,
1.354839 is the *layer ratio*.

### 5.2 Per-channel statistics (from `merge_check.json`)

| channel | dye | mean | max | nonzero % | centroid (um) |
| --- | --- | --- | --- | --- | --- |
| 0 | DAPI | 6.45 | 1051 | 69.4 | 337.8, 467.0 |
| 1 | FITC | 29.26 | 7324 | 97.2 | 458.1, 416.8 |
| 2 | TRITC | 1.12 | 1050 | 65.8 | 356.5, 468.2 |
| 3 | Cy5 | 2.22 | 3169 | 83.5 | 383.7, 434.7 |

Channel 2 (TRITC) is dominated by a uniform speckle background (p99.5 = 29 against a mean
of 1.12) and shows no pronounced structure in its maximum projection. It is kept in the
volume because the acquisition contains it, but it should not be read as a stained channel
without further inspection.

## 6. Cross-channel consistency: what is and is not measurable

The plan originally asked for "inter-channel centroid / correlation deviation <= 0.5 um".
**That metric is not measurable on this data and was replaced by a constructive assertion.**
Phase correlation between different channels at the same Z gives peaks of only
**0.007-0.010** (versus 0.43 for the same channel at adjacent Z) and offsets that jump
between 5 px and 216 px from plane to plane: the four channels image different structures,
so their cross-correlation is noise.

What is asserted instead, and passes:

* all four channels produce **the same AFP grid** (`max |difference| = 0.0 um`, tolerance 1e-9);
* all four channels have **identical shape** `(84, 2048, 2048)`;
* the driver **aborts** if any channel grid differs from the anchor, so a silent
  misalignment cannot reach the output.

That is the property the merge actually needs: same grid, same length, same voxel pitch.

## 7. Products

| file | size | content |
| --- | --- | --- |
| `rescaled_zc_v2.tif` | 2,818,658,448 B | 84 x 4 x 2048 x 2048 uint16 BigTIFF, axes ZCYX, page order `z*sizeC + c` |
| `rescaled_ch0..3_float32.tif` | 1,409,309,452 B each | one channel per file, float32 |
| `parameters.txt` | 312 B | X/Y/Z nm, NA, n1, n2, lambda, crit, in/out slice counts |
| `rescale_v2.json` | 2,883 B | parameters, full AFP grid, sf, tilt decision, timing |
| `merge_check.json` | 1,135 B | grid equality proof and per-channel statistics |
| `per_z_mean.npy` | 2,112 B | per-layer mean per channel |
| `charts\*.png` | 5 files | see section 8 |

The v1 products (`converted_full.tif`, `rescaled_fallback_*`) remain in `data\out\` as
history and are marked **superseded**; nothing was deleted.

## 8. Figures

| figure | content |
| --- | --- |
| `chart_channels_mip.png` | one maximum projection per channel, DAPI highlighted |
| `chart_dapi_before_after_xz.png` | DAPI central XZ, 62 raw planes vs 84 rescaled layers |
| `chart_tilt_estimate.png` | cumulative inter-plane drift vs the 57.7 px a -10 deg tilt would need |
| `chart_sf_curve.png` | sf(z) for Lyakin / None / Loginov, and its wavelength independence |
| `chart_multichannel_alignment.png` | normalised per-layer means of all channels + centroids |

## 9. Known limitations

* **No tilt correction is applied**, because the measurement says there is nothing to
  correct. If the sample were later shown to be tilted, `tilt.py apply_tilt` is available,
  but it would have to be re-derived from data, not from `dAngle`.
* **Channel 2 carries no clear structure**; see section 5.2.
* **Cross-channel registration is not verified by correlation**, only by construction
  (shared grid). A bead-calibration stack would be needed to measure true channel
  registration.
* **Single series**: the file has one series; no multi-position handling.
* The `dRefractIndex1/2 = 1.0` metadata values are the instrument defaults and were
  overridden by the user-confirmed optics (air objective / water sample).
