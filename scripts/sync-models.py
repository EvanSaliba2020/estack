#!/usr/bin/env python3
"""Regenerate both model rosters from a single validated configuration."""

import sys
from pathlib import Path

from roster import sync

if __name__ == "__main__":
    root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    try:
        sync(root)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        sys.exit(f"Cannot sync models: {exc}")
    print(f"Generated both model rosters in {root}")
