#!/usr/bin/env python3
import sys
for line in sys.stdin:
    src, tgt = [part.strip() for part in line.split('|||')[:2]]
    # Echo diagonal alignments
    src_len = len(src.split())
    tgt_len = len(tgt.split())
    aligns = ' '.join(f"{i}-{i}" for i in range(min(src_len, tgt_len)))
    print(f"{src} ||| {tgt} ||| {aligns}")