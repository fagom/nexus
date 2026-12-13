"""Write the low-level design and concurrency exercises (needs Docker).

    cd services/api && uv run python ../../scripts/lld/build_exercises.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "dsa"))

import design  # noqa: E402,F401
import threads  # noqa: E402,F401
from problems_lib import write_all  # noqa: E402

asyncio.run(write_all())
