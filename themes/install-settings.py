#!/usr/bin/env python3
"""Compatibility command for removing old Okolitsa launchers. No custom builds."""
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root if (root / "stock_settings.py").is_file() else root / "shell"))
from stock_settings import use_stock


def main():
    if os.getuid() == 0 or sys.argv[1:] != ["--stock"]:
        sys.exit("Use the system NiriSettings. Run install-settings.py --stock as the desktop user.")
    with use_stock():
        pass


if __name__ == "__main__":
    main()
