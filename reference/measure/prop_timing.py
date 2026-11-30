#!/usr/bin/env python3
"""Pose hold times from the per-frame labels made by prop_poses.py.

Usage: python3 -I prop_timing.py LABELS.npy NAME0,NAME1,...   (names in seed order)

Collapses the label sequence into runs (pose, length in 60 fps frames),
bridging single unlabelled frames between two equal poses.  Prints, for each
entry/exit pattern, how often it occurs and the most common hold lengths of
the inner poses, plus run-length stats per pose.
"""
import collections
import sys

import numpy as np

lab = np.load(sys.argv[1]).astype(int)
names = sys.argv[2].split(',')
for i in np.nonzero(lab < 0)[0]:
    if 0 < i < len(lab) - 1 and lab[i - 1] == lab[i + 1] >= 0:
        lab[i] = lab[i - 1]
runs, s = [], 0
for i in range(1, len(lab) + 1):
    if i == len(lab) or lab[i] != lab[s]:
        runs.append((names[lab[s]] if lab[s] >= 0 else '-', i - s)); s = i
seq = [r[0] for r in runs]

PATTERNS = [
    ['U', 'U.b', 'A1', 'A2', 'A3'], ['U', 'A1', 'A2', 'A3'], ['U', 'B1', 'B2', 'B3'], ['U', 'U.b', 'B1'],
    ['A3', 'A2', 'A1', 'U.b', 'U'], ['A3', 'A2', 'A1', 'U'], ['B3', 'B2', 'B1', 'U'],
]
for pat in PATTERNS:
    k = len(pat)
    hits = [tuple(r[1] for r in runs[j + 1:j + k - 1]) for j in range(len(runs) - k + 1) if seq[j:j + k] == pat]
    print(' > '.join(pat), f'n={len(hits)}', 'inner hold frames (count):', collections.Counter(hits).most_common(4))
for n in names:
    v = np.array([r[1] for r in runs if r[0] == n])
    if len(v):
        print(n, f'runs n={len(v)} min={v.min()} median={np.median(v):g} max={v.max()} total frames={v.sum()}')
