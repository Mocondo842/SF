# SF deploy bundle

Deployment assets, data-processing drivers and test evidence for
[hoogenboom-group/SF](https://github.com/hoogenboom-group/SF)
(depth-dependent rescaling of refractive-index-mismatched microscopy stacks).

This subtree is additive: it does not modify or shadow any upstream file except the
three upstream defects listed under "Upstream fixes".

## Layout

```
deploy/
  requirements-sf-win.txt        dependency set (Windows venv, Python 3.11)
  scripts/
    run_dash_local.py            Dash launcher (rewrites the hardcoded PythonAnywhere path)
    run_dash.cmd  run_voila.cmd  run_pip_install.ps1
    Nd2Dump.java                 Bio-Formats plane dumper, writes z###_c###.raw (v2)
    nd2dump.cmd                  compiles + runs Nd2Dump with the Fiji-bundled JDK
    rescale_channels.py          channel-aware rescaling; one AFP grid for all channels
    tilt.py                      tilt diagnostics (phase correlation) + rigid shear
    make_charts.py               figures for the multi-channel run
  docs/
    WINDOWS_DEPLOYMENT_GUIDE.md  end-to-end Windows deployment, tested
    DEPLOYMENT_REPORT.md         what was installed and verified, round by round
    TEST_REPORT_nd2.md           ND2 test report v2 (supersedes the v1 conclusion)
    MULTICHANNEL_RESCALING.md    why one mapping serves every channel, with numbers
    rescale_v2.json merge_check.json tilt_estimate.json   machine-readable results
  charts/                       figures produced by the run
```

## Upstream fixes (separate, revertable commits)

1. `rescaling_of_microscopy_data/utils.py` - `rescale_stack` returned an all-NaN stack
   when `n1 == n2` (identity scaling gives zero AFP spacing, so the inverse-distance
   weights divide by zero). Now returns identity, and the interpolation loop tolerates
   degenerate spacing instead of dividing by zero.
2. `rescaling_of_microscopy_data/depth_dependent_rescaling.ipynb` - data path and optics
   are read from `SF_DATA_DIR`, `SF_N1`, `SF_N2`, `SF_NA`, `SF_LAMBDA_UM`,
   `SF_PS_XY_UM`, `SF_PS_Z_UM`, `SF_STACK_NAME`, with defaults that reproduce the
   shipped example.
3. `dash/app.py` - the CSV-export callback declared `critval` as an Input but never
   accepted it as a parameter, so `display_graph(...)` raised `NameError` on export.

## Quick start (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File deploy\scripts\run_pip_install.ps1
deploy\scripts\run_dash.cmd
```

For the full pipeline (ND2 -> planes -> rescaling -> charts) see
`docs/WINDOWS_DEPLOYMENT_GUIDE.md`.

## Data policy

No microscopy data is committed. `.gitignore` excludes `*.nd2`, `*.tif`, `*.raw`,
`*.bin`, `*.npy` and `__pycache__`; the repository stays under 10 MB.
