import sys
import tifffile, numpy as np
p = sys.argv[1]
with tifffile.TiffFile(p) as tf:
    print("series_count", len(tf.series))
    for i, s in enumerate(tf.series):
        print("series", i, "shape", s.shape, "axes", s.axes, "pages", len(s.pages))
    print("total_pages", len(tf.pages))
    print("page0", tf.pages[0].shape, tf.pages[0].dtype)
    print("page_last", tf.pages[-1].shape)