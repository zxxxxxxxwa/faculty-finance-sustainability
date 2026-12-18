"""All generated files live under build, including plotting and R caches."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
DATA = ROOT / "data"
RESULTS = ROOT / "results"
CACHE = BUILD / ".cache"
CACHE.mkdir(parents=True, exist_ok=True)
for key in ("TMPDIR", "TMP", "TEMP", "XDG_CACHE_HOME", "MPLCONFIGDIR"):
    os.environ[key] = str(CACHE)
