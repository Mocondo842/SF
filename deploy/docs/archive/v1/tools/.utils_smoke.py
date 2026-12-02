import sys
sys.path.insert(0, r"C:\\Users\\<LAB_USER>\\APP\\ImageSF\\SF")
import numpy as np
import matplotlib; matplotlib.use("Agg")
from rescaling_of_microscopy_data.utils import rescale_stack, scaling_factor_from_nfp
a = np.arange(5 * 8 * 9, dtype=np.float64).reshape(5, 8, 9)
r1, g1, a1, n1_ = rescale_stack(a, 0.45, 1.0, 1.0, 0.461, 2.241875)
print("identity_nan", int(np.isnan(r1).sum()), "shape", r1.shape, "layers", len(g1))
r2, g2, a2, n2_ = rescale_stack(a, 0.45, 1.0, 1.33, 0.461, 2.241875)
print("mismatch_nan", int(np.isnan(r2).sum()), "shape", r2.shape, "layers", len(g2))
nfp = np.arange(62, dtype=float) * 2.241875; nfp[0] = 1e-9
sf = scaling_factor_from_nfp(nfp, 0.45, 1.0, 1.33, 0.461)
print("sf_min %.9f sf_max %.9f" % (sf.min(), sf.max()))