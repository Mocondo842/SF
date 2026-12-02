r"""
Local Windows/cross-platform launcher for hoogenboom-group/SF dash/app.py.

Usage:
    python run_dash_local.py
    python run_dash_local.py --sf-dir path\to\SF --port 8050
"""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SF Dash app locally")
    parser.add_argument(
        "--sf-dir",
        type=Path,
        default=Path.cwd(),
        help="Path to the cloned SF repository root (default: current directory)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8050, help="Bind port (default: 8050)")
    args = parser.parse_args()

    dash_dir = (args.sf_dir / "dash").resolve()
    app_file = dash_dir / "app.py"
    if not app_file.is_file():
        raise FileNotFoundError(f"Cannot find {app_file}. Pass --sf-dir pointing to the SF repo root.")

    source = app_file.read_text(encoding="utf-8")
    # Replace hardcoded PythonAnywhere path with local dash/ directory (POSIX slashes avoid backslash escapes)
    local_prefix = dash_dir.as_posix().rstrip("/") + "/"
    patched = source.replace("/home/axialscaling/mysite/", local_prefix)

    namespace: dict = {"__name__": "__main__", "__file__": str(app_file)}
    exec(compile(patched, str(app_file), "exec"), namespace)

    app = namespace["app"]
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
