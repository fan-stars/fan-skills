#!/usr/bin/env python3
"""复核 hash 后用临时文件和 fsync 替换。"""

import sys

from sync_txn import main_apply

if __name__ == "__main__":
    sys.exit(main_apply())
