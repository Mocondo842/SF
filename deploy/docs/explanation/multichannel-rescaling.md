# Multi-channel rescaling: one mapping for every channel

Question: for a 4-channel ND2 acquired on the same grid, do the channels need
separate depth-dependent rescaling, or can one mapping serve all of them?

Short answer for this data: **one mapping, and it is not an approximation - the four
channels are provably on the same AFP grid.**

## 1. What the rescaling actually does

`utils.rescale_stack` computes, for each input plane `k` at nominal focal position
`nfp_k = k * ps_z`, a scaling factor `sf(nfp_k)` from the refractive-index mismatch, then
places that plane at the true (aberration-corrected) focal position `afp_k = nfp_k * sf_k`.
It then resamples onto a regular grid `arange(0, afp_last, ps_z)` by inverse-distance
weighting between the two neighbouring planes.

Everything in that procedure is a function of:

* the geometry (`ps_z`, plane count) - identical for all channels by construction;
* the optics (`NA`, `n1`, `n2`) - identical, same specimen, same objective;
* the wavelength `lambda_0`.

So the only channel-dependent ingredient is `lambda_0`.

## 2. Here the wavelength does not matter at all

With NA 0.45, n1 1.0, n2 1.33 and `crit=Lyakin`, the scaling factor is **capped** for the
whole stack: the Lyakin critical value is

```
sf_crit = 1.363177677
```

and the uncapped curve only falls to that level at a depth that depends on wavelength:

| lambda | crossover depth | stack depth | capped? |
| --- | --- | --- | --- |
| 0.405 um | 149.5 um | 136.75 um | yes, everywhere |
| 0.461 um | 170.2 um | 136.75 um | yes, everywhere |
| 0.700 um | 258.4 um | 136.75 um | yes, everywhere |

Evaluating the upstream function over all 62 input planes gives `sf_min = sf_max =
1.363177677` for every one of those wavelengths; **max |delta sf| = 0.0**. The measured
output confirms it: `sf_min = 1.3617`, `sf_max = 1.36318` across the resampled grid (the
small residual is the grid being defined on AFP, not on NFP), and every channel produced
**84 layers**.

This is why "use each channel's own lambda" and "use 0.461 um everywhere" are numerically
identical here. The driver uses 0.461 um for all channels so the result is reproducible and
explainable, and asserts the grids match.

## 3. Recommended procedure (what `rescale_channels.py` implements)

1. Pick the anchor channel - here **channel 0, DAPI, 405 nm excitation, 429-474 nm
   emission**. It is identified from `sFluorescentDye` and `vectEmissionsFrom0`, not guessed.
2. Rescale the anchor and record its full AFP grid (`afp_new_stack`).
3. Push every other channel through the same `rescale_stack` call with the same optics and
   wavelength, obtaining its own AFP grid.
4. **Assert** `len(grid)` equal and `np.allclose(grid_c, grid_anchor, atol=1e-9, rtol=0)`.
   If not, abort - never silently resample onto a different grid.
5. Write one BigTIFF with axes ZCYX and page order `z*sizeC + c`, so downstream readers see
   all channels already co-registered in Z.

Step 4 is the whole point: "all channels on one grid" becomes a checked invariant rather
than a hope.

## 4. When channels WOULD need separate treatment

| situation | needs separate mapping? | why |
| --- | --- | --- |
| same specimen, same objective, same medium | **no** | optics identical; only lambda differs, and it cancels out under the cap |
| uncapped theory (`crit=None`) at strong mismatch | **yes** | sf becomes genuinely lambda-dependent at shallow depth (the uncapped curve differs by up to ~0.02 between 0.429 um and 0.737 um at 1-3 um depth) |
| different immersion per channel (e.g. sequential acquisition with an oil channel) | **yes** | n1/n2 change, so the mapping changes |
| chromatic focal shift of the objective | **separate XY registration**, not Z rescaling | a constant Z offset per channel, measurable on beads |

Even when separate mappings are needed, the channels must still end up on a **common** grid
before merging - otherwise the volume is inconsistent along Z.

## 5. What goes wrong if only one channel is rescaled

If the DAPI channel is rescaled (62 -> 84 layers, 186.08 um of AFP) and the others are left
at 62 planes (136.75 um of NFP), a merge produces:

* an axial length difference of **49.33 um** (84 - 62 = 22 layers, but the real span
  difference is 186.08 - 136.75 um);
* a progressive slice misalignment, growing to about 22 layers at the bottom of the stack;
* intensity-weighted artefacts wherever channels are combined.

Rescaling all four channels with one mapping removes the problem at the source, at the cost
of 22 extra layers per channel.

## 6. Cost

| item | value |
| --- | --- |
| rescaled volume (all channels) | 84 x 4 x 2048 x 2048 uint16 = **2.82 GB** |
| float64 working copy of one channel | 62 x 2048 x 2048 x 8 = 2.08 GB |
| peak if all four channels were held as float64 | 11.3 GB (not needed - the driver is channel-serial) |
| runtime | **30.6 s** for 4 channels |

## 7. Reproduce

```
python deploy/scripts/rescale_channels.py \
    --planes-dir <planes_zc> --sf-dir <SF checkout> --out <out dir> \
    --size-c 4 --size-z 62 --anchor 0 \
    --NA 0.45 --n1 1.0 --n2 1.33 --lam 0.461 --crit Lyakin --tilt auto
```

Read the result as `tifffile.imread(path, series=0)` -> shape `(84, 4, 2048, 2048)`,
axes `ZCYX`.
