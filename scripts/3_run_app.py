"""Entrypoint: launch the Streamlit UI.

This is a thin convenience wrapper. The standard way to launch the
app is:

    streamlit run app/streamlit_app.py

This script does the same thing, useful when you want a single
command name across all three pipeline stages.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    """Spawn `streamlit run app/streamlit_app.py`."""
    root = Path(__file__).resolve().parent.parent
    app_path = root / "app" / "streamlit_app.py"
    if not app_path.exists():
        raise FileNotFoundError(f"Streamlit app not found at {app_path}")
    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path)]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
