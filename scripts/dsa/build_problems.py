"""Write the DSA practice problems (needs Docker: hidden expectations are computed in the sandbox).

    cd services/api && uv run python ../../scripts/dsa/build_problems.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import problems_a  # noqa: E402,F401
import problems_b  # noqa: E402,F401
from problems_lib import write_all  # noqa: E402

asyncio.run(write_all())
