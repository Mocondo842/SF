"""Cross-platform launcher for the SF Dash app.

Upstream app.py hardcodes the PythonAnywhere path /home/axialscaling/mysite/.
This launcher rewrites that prefix to the checkout location at run time instead of
editing upstream, so the deployed copy stays byte-identical to the fork.
"""
import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Run the SF Dash app locally")
    ap.add_argument("--sf-dir", type=Path, default=Path.cwd(),
                    help="SF repository root (default: current directory)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8050)
    args = ap.parse_args()

    dash_dir = (args.sf_dir / "dash").resolve()
    app_file = dash_dir / "app.py"
    if not app_file.is_file():
        raise FileNotFoundError("Cannot find %s. Pass --sf-dir pointing at the SF repo root." % app_file)

    source = app_file.read_text(encoding="utf-8")
    # POSIX-style slash avoids backslash-escape problems inside the generated source.
    local_prefix = dash_dir.as_posix().rstrip("/") + "/"
    patched = source.replace("/home/axialscaling/mysite/", local_prefix)

    namespace = {"__name__": "__main__", "__file__": str(app_file)}
    exec(compile(patched, str(app_file), "exec"), namespace)

    namespace["app"].run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
