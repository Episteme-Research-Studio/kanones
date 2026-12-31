"""Run the bundled Kanones command line: python3 scripts/kn.py read FILE --column date ..."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kanones.cli import main

sys.exit(main())
