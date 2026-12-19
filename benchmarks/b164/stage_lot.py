#!/usr/bin/env python3
"""Stage a small sourced, original Italian lot without mutating any baseline."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sqlite3
import sys
import unicodedata

BETA_SHA='fdd5222ffcc7a254c4bd1df98f619542a8a013bc9268267918c3e17361d8fe4f'
B130_SHA='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
HISTORY_SHA='951429f5da0a795e6881f9a5fce3ab8822443daf9b471a5009ab41c1c07e8b42'
LOT=Path(__file__).with_name('scholastic.json')

def key(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.strip().casefold())
                   if not unicodedata.combining(c)).replace('æ','ae').replace('œ','oe')

def digest(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def readonly(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)

def build(beta_path, core_path, historical_path):
    for p,s in [(beta_path,BETA_SHA),(core_path,B130_SHA),(historical_path,HISTORY_SHA)]:
        if digest(p)!=s:
            raise ValueError(f'Unreviewed baseline {p.name}')
    beta=json.loads(beta_path.read_text())
    lot=json.loads(LOT.read_text())
    if len(beta)!=4557 or any(not i.isascii() or not i.isdecimal() for i in beta):
        raise ValueError('Unexpected public format')
    with readonly(core_path) as c:
        old={key(w) for pair in c.execute('select lemma,search_key from entry') for w in pair}
    with readonly(historical_path) as h:
        history={key(w) for (w,) in h.execute('select key from keys')}
    seen={key(row[0]) for row in beta.values()}
    staged=dict(beta)
    new={}
    counter=max(map(int,beta))
    for row in lot:
        lemma=key(row['lemma'])
        if lemma in (old|history|seen):
            raise ValueError(f'Duplicate headword {lemma}')
        if not (row['source'].startswith('https://www.corpusthomisticum.org/')
                and row['locator'] and row['attested'] and len(row['it'])==2):
            raise ValueError(f'Missing source evidence {lemma}')
        seen.add(lemma)
        counter+=1
        identifier=str(counter)
        staged[identifier]=[row['lemma'],row['pos'],row['it'],row['locator'],row['source'],row['attested'],'Latino scolastico']
        new[identifier]=row
    return staged,new

def validate(data,new):
    direct={}
    inverse={}
    for i,row in data.items():
        lemma,_,glosses=row[:3]
        direct.setdefault(key(lemma),set()).add(i)
        for g in glosses:
            inverse.setdefault(key(g),set()).add(i)
    for i,row in new.items():
        if direct[key(row['lemma'])]!={i} or inverse[key(row['it'][0])]!={i}:
            raise ValueError(f'Ambiguous exact lookup for candidate {i}')
    for lemma,italian in [('feodum','feudo'),('hosanna','hosanna')]:
        if not direct.get(lemma,set()) & inverse.get(italian,set()):
            raise ValueError(f'Lost known beta lookup {lemma}')
    if 'scutagium' not in direct:
        raise ValueError('Lost scutagium')
    return {'entries':len(data),'additions':len(new),'direct_exact':len(new),'inverse_exact':len(new)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('beta','b130','historical','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    data,new=build(a.beta,a.b130,a.historical)
    stats=validate(data,new)
    a.output.mkdir()
    for name,obj in [('vocabolario-originale.json',data),('sources-b164.json',new)]:
        (a.output/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
    print(json.dumps(stats))
