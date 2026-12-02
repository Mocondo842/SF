import numpy as np, tifffile, tempfile, os
from pathlib import Path
d = Path(tempfile.mkdtemp())
layers, size_c, h, w = 5, 3, 32, 40
mm_path = d / "_stack_zc_uint16.bin"
mm = np.memmap(mm_path, dtype=np.uint16, mode="w+", shape=(layers, size_c, h, w))
for z in range(layers):
    for c in range(size_c):
        mm[z, c] = z * 100 + c
mm.flush()
raw = np.memmap(mm_path, dtype=np.uint16, mode="r", shape=(layers, size_c, h, w))
out = d / "out.tif"
tifffile.imwrite(out, raw, bigtiff=True)
with tifffile.TiffFile(out) as tf:
    print("series", len(tf.series), "shape", tf.series[0].shape, "axes", tf.series[0].axes, "pages", len(tf.series[0].pages))
    print("pages_total", len(tf.pages))
    print("value z=2 c=1 ->", int(tf.series[0].asarray()[2, 1, 0, 0]), "expected", 201)
print("SIZE", out.stat().st_size)