"""Experimental Italian-to-Latin heading candidates, separated from Latin rules."""
import re, statistics
# A comma can be separated by OCR; a coordinated head is still one candidate.
HEAD=re.compile(r"^[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:\s+e\s+[A-ZÀ-ÖØ-Þ][^\W\d_]*)?\s*,\s*\S",re.UNICODE)

def inverse_candidates(cols):
    result=[]
    for side in ('L','R'):
        body=sorted((r for r in cols[side] if .20<=r['top']<=.90),key=lambda r:(r['top'],r['line']))
        if len(body)<12:continue
        origin=statistics.median(r['x'] for r in body)
        inset=[r['x'] for r in body if .008<=r['x']-origin<=.036 and HEAD.match(' '.join(r['words']))]
        if len(inset)<3:continue
        center=statistics.median(inset)
        for r in sorted(cols[side],key=lambda r:(r['top'],r['line'])):
            if r['top']<=.94 and abs(r['x']-center)<=.005 and HEAD.match(' '.join(r['words'])):
                result.append((side,r['line']))
    return result
