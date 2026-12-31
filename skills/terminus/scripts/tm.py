"""Run the bundled Terminus command line: python3 scripts/tm.py read FILE --column date ..."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from terminus.cli import main

sys.exit(main())
