import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
for root in [BACKEND_ROOT, PROJECT_ROOT]:
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
