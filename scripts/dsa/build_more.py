"""Write the second batch of practice problems only (needs Docker).

    cd services/api && uv run python ../../scripts/dsa/build_more.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import problems_c  # noqa: E402,F401
import problems_d  # noqa: E402,F401
from problems_lib import write_all  # noqa: E402

asyncio.run(write_all())
