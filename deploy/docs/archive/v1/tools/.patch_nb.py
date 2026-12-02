import json, sys
p = sys.argv[1]
nb = json.load(open(p, encoding="utf-8"))
new = [
    "# parameters (override with SF_* environment variables; defaults reproduce the shipped example)",
    "import os",
    "",
    "",
    "def _envf(name, default):",
    "    return float(os.environ.get(name, default))",
    "",
    "",
    "n1 = _envf(\"SF_N1\", 1.)",
    "n2 = _envf(\"SF_N2\", 1.46)",
    "",
    "NA = _envf(\"SF_NA\", 0.8)",
    "lam_0 = _envf(\"SF_LAMBDA_UM\", 0.58)",
    "",
    "ps_xy = _envf(\"SF_PS_XY_UM\", 0.068)",
    "ps_z = _envf(\"SF_PS_Z_UM\", 1.03)",
    "",
    "# load files",
    "location = os.environ.get(\"SF_DATA_DIR\", \"./data\")  # directory holding the stack",
    "if not location.endswith(os.sep):",
    "    location = location + os.sep",
    "stack_name = os.environ.get(\"SF_STACK_NAME\", "
    "    \"tdtom_sx621_m1_sld2_slc3_whitematter_20x_12zoom_xyoptimal170_zoptimal103_s.tif\")",
    "stack = load_stack(location + stack_name)",
    "shape_stack = np.shape(stack)",
]
src = [line + "\n" for line in new[:-1]] + [new[-1]]
hits = 0
for cell in nb["cells"]:
    text = "".join(cell["source"])
    if cell["cell_type"] == "code" and "# parameters" in text and "location =" in text:
        cell["source"] = src
        cell["outputs"] = []
        cell["execution_count"] = None
        hits += 1
if hits != 1:
    raise SystemExit("expected exactly 1 matching cell, got %d" % hits)
with open(p, "w", encoding="utf-8") as fh:
    json.dump(nb, fh, indent=1, ensure_ascii=False)
    fh.write("\n")
print("PATCHED notebook cells:", hits)