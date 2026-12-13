"""Regenerate content/dsa from the module scripts."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

for f in sorted(Path(__file__).parent.glob("m[0-9][0-9]_*.py")):
    importlib.import_module(f.stem).build()
    print("built", f.stem)
