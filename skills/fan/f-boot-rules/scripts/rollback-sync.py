#!/usr/bin/env python3
"""只恢复本事务写入且 hash 仍匹配的文件。"""

import sys

from sync_txn import main_rollback

if __name__ == "__main__":
    sys.exit(main_rollback())
