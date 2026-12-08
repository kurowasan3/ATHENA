"""教材の自動検算（pytest）。講義・問題の verification.checks から参照される。"""

import sys
from pathlib import Path

CHECKS_DIR = Path(__file__).resolve().parent
ROOT = CHECKS_DIR.parent
sys.path.insert(0, str(CHECKS_DIR))
