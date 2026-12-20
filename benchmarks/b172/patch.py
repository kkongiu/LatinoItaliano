"""Add safe single-word synonym-list matching to a pinned B171 candidate."""
import hashlib
from pathlib import Path
import sys

source, dest = map(Path, sys.argv[1:])
raw = source.read_bytes()
if hashlib.sha256(raw).hexdigest() != 'f793859c2eeeb459691e5c257917705488bd7da3571a018d42f0d9833a649203':
    raise ValueError('Unexpected B171 candidate')
js = raw.decode()
matches = {
    'const own=': r'''const bareList=/^[\p{L}]+(?:\s*,\s*[\p{L}]+){1,3}$/u;
const terms=g=>bareList.test(g)?g.split(/\s*,\s*/):[];
const own=''',
    'gloss:r[2].map(plain)}': 'gloss:r[2].map(plain), synonyms:r[2].map(plain).flatMap(terms)}',
    'hits.includes(word)?6:': 'hits.includes(word)?6:x.synonyms.includes(word)?5:',
}
for old, new in matches.items():
    if js.count(old) != 1:
        raise ValueError(f'Unexpected candidate structure: {old}')
    js = js.replace(old, new)
with dest.open('x') as out:
    out.write(js)
