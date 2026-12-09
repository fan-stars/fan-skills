#!/usr/bin/env python3
# 把 git diff -U0 的新文件行区间输出成 a:b,c:d
import re
import sys

ranges = []
for line in sys.stdin:
    m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", line)
    if not m:
        continue
    start = int(m.group(1))
    count = int(m.group(2)) if m.group(2) is not None else 1
    if count == 0:
        continue
    ranges.append(f"{start}:{start + count - 1}")
print(",".join(ranges))
