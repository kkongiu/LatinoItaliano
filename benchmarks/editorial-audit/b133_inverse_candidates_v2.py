"""Experimental heading recognition for sparse and numbered inverse columns."""
import re
from statistics import median
from b133_inverse_candidates import HEAD
from b133_frozen_alignment import split_prefix

NUMBERED = re.compile(r'^\d+[.)\:]')

def heading(words):
    if words and NUMBERED.match(words[0]):
        words, _ = split_prefix(words)
    return bool(HEAD.match(' '.join(words)))

def inverse_candidates_v2(cols):
    result=[]
    for side in ('L','R'):
        body=[r for r in cols[side] if .20<=r['top']<=.90]
        if len(body)<12:
            continue
        origin=median(r['x'] for r in body)
        eligible=[r for r in cols[side] if .055<=r['top']<=.94
                  and .008<=r['x']-origin<=.036 and heading(r['words'])]
        core=[r['x'] for r in eligible if .20<=r['top']<=.90]
        anchors=core if len(core)>=3 else [r['x'] for r in eligible]
        if len(anchors)<2:
            continue
        center=median(anchors)
        # Require two agreeing inset anchors before allowing a sparse-column result.
        if sum(abs(x-center)<=.005 for x in anchors)<2:
            continue
        result.extend((side,r['line']) for r in sorted(eligible,key=lambda r:(r['top'],r['line']))
                      if abs(r['x']-center)<=.005)
    return result
