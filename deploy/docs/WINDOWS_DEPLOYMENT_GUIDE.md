# SF on Windows - deployment guide (tested)

Target: Windows 11 Pro, no system-wide Java required, no network access to github.com.
Paths below use `<IMG>` for the project root (in the test host:
`C:\Users\<LAB_USER>\APP\ImageSF`) and `<FIJI>` for a Fiji install.

## 0. Directory layout

```
<IMG>\
  SF\                     git checkout of hoogenboom-group/SF
    .venv\                Python venv (must be rebuilt if SF\ moves)
  scripts\                drivers from deploy\scripts
  data\in\                 source .nd2 and the dumped planes
    planes_zc\            z###_c###.raw from Nd2Dump v2
  data\out\v2\            rescaled volumes + charts
  logs\                   every command writes here
```

## 1. Python environment

```powershell
powershell -ExecutionPolicy Bypass -File deploy\scripts\run_pip_install.ps1
```

The script creates `<SF>\.venv`, installs `deploy\requirements-sf-win.txt`, and is safe to
re-run. Verified versions: numpy 1.26.4, scipy 1.17.1, pandas 3.0.6, tifffile 2026.3.3,
scikit-image 0.26.0, dash 2.18.2, plotly 5.24.1.

Notes that cost time when rediscovered:

* `numpy<2` is mandatory - the pinned scipy/skimage/PSF-Extractor combination breaks on numpy 2.
* `setuptools<81` is mandatory - PSF-Extractor still imports `pkg_resources`.
* A venv **cannot be moved**: `voila.exe` / `jupyter-lab.exe` embed the absolute prefix.
  Rebuild it after moving `<SF>`.

## 2. ND2 -> per-plane `.raw` (Bio-Formats via Fiji's bundled JDK)

Fiji's macro path is not usable headless (the launcher exits 0 with no output, and
`ij.ImageJ -batch` throws `java.awt.HeadlessException` when the Bio-Formats importer
initialises AWT). Call the Bio-Formats Java API directly instead:

```powershell
deploy\scripts\nd2dump.cmd "D:\path\to\file.nd2"
```

That is equivalent to:

```
"<FIJI>\java\win64\zulu21...\bin\javac.exe" -cp "<FIJI>\jars\*" -d scripts scripts\Nd2Dump.java
"<FIJI>\java\win64\zulu21...\bin\java.exe"  -Xmx16g -cp "scripts;<FIJI>\jars\*" \
    Nd2Dump "<file.nd2>" "<IMG>\data\in\planes_zc" "<IMG>\logs\nd2_channels.txt" 4 62
```

The trailing `4 62` forces `sizeC=4, sizeZ=62` only if the reader's own geometry is
inconsistent with `imageCount`; when the reader agrees (it does for this file) they are
ignored and the metadata file says `geometry_note = reader geometry`.

## 3. Multi-channel plane naming (the rule that matters)

**A multi-channel ND2 is not a long Z stack.** Bio-Formats returns planes in
`dimensionOrder=XYCZT`, i.e. **channel-fastest**: `index = c + sizeC * z`.

`Nd2Dump` v2 therefore writes `z%03d_c%d.raw` with `z = i / sizeC`, `c = i % sizeC`.
Never reconstruct a stack from file order alone:

```python
stack_c = np.stack([np.fromfile(f"z{z:03d}_c{c}.raw", np.uint16).reshape(2048, 2048)
                    for z in range(62)])
```

Check the interleave before trusting any analysis: taking every 4th plane as one series must
give high neighbour correlation (here 0.92-0.99), while four consecutive blocks of 62 must not
(here 0.13-0.26).

## 4. Depth-dependent rescaling (multi-channel)

```powershell
python scripts\rescale_channels.py --planes-dir "<IMG>\data\in\planes_zc" ^
    --sf-dir "<IMG>\SF" --out "<IMG>\data\out\v2" ^
    --size-c 4 --size-z 62 --anchor 0 ^
    --NA 0.45 --n1 1.0 --n2 1.33 --lam 0.461 --crit Lyakin --tilt auto
```

`--anchor 0` is the DAPI channel; its AFP grid is reused by every other channel and the
driver aborts if any grid differs. See `MULTICHANNEL_RESCALING.md` for why this is exact
here and when it would not be.

## 5. Tilt

```powershell
python scripts\tilt.py --planes-dir "<IMG>\data\in\planes_zc" --estimate --out "<IMG>\logs"
```

Reports inter-plane drift from phase correlation. If the measured angle is below 0.2 deg the
rescaling runs as identity (this is the case for the tested file: -0.011 deg, while the
metadata `dAngle=-10` is a `GalvanoScanner` scan-field parameter).

## 6. Charts

```powershell
python scripts\make_charts.py --out-dir "<IMG>\data\out\v2" ^
    --charts-dir "<IMG>\data\out\v2\charts" --planes-dir "<IMG>\data\in\planes_zc" ^
    --size-c 4 --size-z 62 --layers 84 --tilt-json "<IMG>\logs\tilt_estimate.json"
```

## 7. Services and verification

```powershell
deploy\scripts\run_dash.cmd 8050
deploy\scripts\run_voila.cmd 8866
```

Acceptance for a healthy deployment:

```
http://127.0.0.1:8050/                  200
http://127.0.0.1:8050/_dash-layout      200
http://127.0.0.1:8050/_dash-dependencies 200
http://127.0.0.1:8866/                  200
```

To start detached over WinRM, use `Invoke-CimMethod Win32_Process Create` with a `.cmd`
wrapper; `Start-Process` dies with the WinRM session, and `schtasks` created for a
non-interactive user does not run (last result 267011).

## 8. Troubleshooting

| symptom | cause | fix |
| --- | --- | --- |
| whole rescaled stack is NaN | `rescale_stack` with `n1 == n2` (zero AFP spacing, 1/0) | fixed upstream in this fork; the driver also guards |
| `IndexError: list index out of range` reading a page | TIFF was written as 336 separate 2-D series | write the whole 4-D memmap in one `TiffWriter.write` call with `metadata={"axes": "ZCYX"}` |
| `javac: file not found` | no system Java | use `<FIJI>\java\win64\...\bin\javac.exe` |
| `HeadlessException` in conversion | Fiji macro path needs AWT | use `Nd2Dump` (Bio-Formats API) |
| `pkg_resources` deprecation crash | setuptools >= 81 | pin `setuptools<81` |
