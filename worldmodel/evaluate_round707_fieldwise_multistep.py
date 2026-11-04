from __future__ import annotations

import sys

from evaluate_round700_multistep_consistency import main


if __name__ == "__main__":
    sys.argv = [sys.argv[0], "707"]
    main()
