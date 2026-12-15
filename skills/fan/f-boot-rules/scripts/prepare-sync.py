#!/usr/bin/env python3
"""生成候选和 manifest。不写工作区文件。"""

import sys

from sync_txn import main_prepare

if __name__ == "__main__":
    sys.exit(main_prepare())
