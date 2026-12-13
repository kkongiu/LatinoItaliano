#!/usr/bin/env python3
"""B097-B102: conservative POS enrichment, preserving every entry and sense."""
import argparse, hashlib, json, sqlite3, re, tempfile
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

POS = {
 "noun":"sostantivo","n":"sostantivo","substantive":"sostantivo","substantivum":"sostantivo","sostantivo":"sostantivo",
 "verb":"verbo","v":"verbo","verbum":"verbo","verbo":"verbo",
 "adj":"aggettivo","adjective":"aggettivo","adiectivum":"aggettivo","aggettivo":"aggettivo",
 "adv":"avverbio","adverb":"avverbio","adverbium":"avverbio","avverbio":"avverbio",
 "pron":"pronome","pronoun":"pronome","pronomen":"pronome","pronome":"pronome",
 "prep":"preposizione","preposition":"preposizione","praepositio":"preposizione","preposizione":"preposizione",
 "conj":"congiunzione","conjunction":"congiunzione","coniunctio":"congiunzione","congiunzione":"congiunzione",
 "interj":"interiezione","interjection":"interiezione","interiectio":"interiezione","interiezione":"interiezione",
 "num":"numerale","numeral":"numerale","numerale":"numerale","number":"numerale",
 "participle":"participio","part":"participio","participio":"participio",
 "propernoun":"nome proprio","propn":"nome proprio","propername":"nome proprio","nome proprio":"nome proprio",
 "particle":"particella","particella":"particella","intj":"interiezione","adp":"preposizione",
 "cconj":"congiunzione","sconj":"congiunzione"
}
def normalize_pos(value):
    v=re.split(r'[/#]',str(value))[-1].strip().lower().rstrip('.')
    return POS.get(v) or POS.get(v.replace('_','').replace(' ',''))
def local_tag(e):return e.tag.rsplit('}',1)[-1]
def direct_pos(xml):
    node=ET.fromstring(xml)
    out=set()
    # Do not use classifications of quoted words or nested senses.
    for child in node:
        group=[child] if local_tag(child)=='pos' else list(child) if local_tag(child) in ('gramGrp','form') else []
        for x in group:
            if local_tag(x)=='pos':
                p=normalize_pos(''.join(x.itertext()))
                if p:out.add(p)
    return out
def header_evidence(xml):
    node=ET.fromstring(xml)
    out=set()
    parts=[]
    if node.text:parts.append(node.text)
    for child in node:
        tag=local_tag(child)
        if tag in ('sense','cit','quote','bibl','etym','usg','ref'):break
        if tag in ('gen','gender'):
            if re.fullmatch(r'\s*(?:m|f|n|masc|fem|neut|comm)\.?\s*', ''.join(child.itertext()),re.I):out.add('sostantivo')
        if tag in ('pos','gramGrp','form','orth','itype','gen','gender','gram','tns','mood','subc','pron'):
            parts.append(''.join(child.itertext()))
        if child.tail:parts.append(child.tail)
    header=' '.join(parts)[:220]
    patterns={
       'verbo':r'(?<!\w)(?:v\.\s*(?:a|n|dep|impers|neutr|act)|verb(?:um)?\.?|depon\.|dep\.|intrans\.|trans\.)',
       'aggettivo':r'(?<!\w)(?:adj\.|adject(?:ive)?\.?)',
       'avverbio':r'(?<!\w)(?:adv\.|adverb(?:ium)?\.?)',
       'pronome':r'(?<!\w)(?:pron\.|pronoun)',
       'preposizione':r'(?<!\w)(?:prep\.|preposition)',
       'congiunzione':r'(?<!\w)(?:conj\.|conjunction)',
       'interiezione':r'(?<!\w)(?:interj\.|interjection)',
       'numerale':r'(?<!\w)(?:num\.|numeral)',
       'participio':r'(?<!\w)(?:partic\.|participle)',
       'sostantivo':r'(?<!\w)(?:subst\.|substantive|noun|[mfn]\.\s*(?=,|;|$))'
    }
    for pos,pattern in patterns.items():
        if re.search(pattern,header,re.I):out.add(pos)
    return out

def residual_evidence(xml,lemma):
    node=ET.fromstring(xml)
    out=set()
    # Restrict evidence to the entry head, never quotation or translation prose.
    parts=[node.text or '']
    for child in node:
        t=local_tag(child)
        if t in ('sense','cit','quote','bibl','etym','usg','ref','def','trans'):break
        if t in ('gramGrp','form','itype','gram','pos','gen','gender','orth','tns','mood','subc'):
            parts.append(''.join(child.itertext()))
        parts.append(child.tail or '')
    head=' '.join(parts)[:250]
    for pattern,pos in [
      (r'\b(?:v\.\s*(?:depon|impers|pass|freq|intens|desid|inch|inchoat)|inchoat\.|frequentat\.|impers\.)','verbo'),
      (r'\b(?:compar\.|superl\.)\s*(?:of|from)\b','aggettivo'),
      (r'\b(?:adv\.|adverb)\s*(?:of|from)\b','avverbio'),
      (r'\b(?:praep\.|prepos\.)','preposizione'),
      (r'\b(?:conjunct\.|conjunctive particle)\b','congiunzione'),
      (r'\b(?:interject\.|exclamation)\b','interiezione'),
      (r'\b(?:pron\.\s*(?:pers|dem|rel|indef|interrog|poss)|pronomen)\b','pronome'),
      (r'\b(?:proper name|name of a (?:town|city|river|mountain|person))\b','nome proprio'),
      (r'\b(?:patronym\.|patronymic noun)\b','sostantivo')]:
        if re.search(pattern,head,re.I):out.add(pos)
    # Endings alone are never sufficient. Require a second source below.
    k=lemma.lower()
    suffix=set()
    if re.search(r'(?:itas|tudo|tio|sio|mentum|arium|trix|tor|tura|tus)$',k):suffix.add('sostantivo')
    if re.search(r'(?:bilis|osus|ivus|icus|alis|aris|ensis)$',k):suffix.add('aggettivo')
    if re.search(r'(?:iter|tim)$',k):suffix.add('avverbio')
    return out,suffix

def reverse_audit(db):
    result={}
    for word in ('casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare'):
        q="""SELECT DISTINCT e.id,e.lemma,e.pos FROM entry e JOIN sense s ON s.entry_id=e.id
             JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0"""
        rows=db.execute(q,(word,)).fetchall()
        result[word]={'results':len(rows),'unknown':sum(not r[2] or r[2].lower()=='unknown' for r in rows)}
    return result

def digest(db, query):
    h=hashlib.sha256()
    for r in db.execute(query):
        h.update(json.dumps(r,ensure_ascii=False,separators=(',',':')).encode());h.update(b'\n')
    return h.hexdigest()
def classify(db, ls, lila):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("ATTACH DATABASE ? AS ls",(ls.resolve().as_uri()+'?mode=ro',))
    db.execute("ATTACH DATABASE ? AS lila",(lila.resolve().as_uri()+'?mode=ro',))
    rows=db.execute("SELECT id,lemma,search_key,pos FROM entry ORDER BY id").fetchall()
    unknown=lambda p:p is None or not p.strip() or p.strip().lower()=='unknown'
    before=sum(unknown(r[3]) for r in rows)
    # All source locators, not spelling-based merges.
    source={}
    headers={}
    residual={}
    reverse_before=reverse_audit(db)
    for eid,xml in db.execute("""SELECT es.entry_id,r.source_xml FROM entry_source es
      JOIN source_document d ON d.id=es.document_id AND d.source_key='perseus-ls'
      JOIN ls.entry_source ss ON ss.locator=es.locator JOIN ls.tei_entry_raw r ON r.entry_id=ss.entry_id"""):
        source[eid]=direct_pos(xml)
        headers[eid]=header_evidence(xml)
        residual[eid]=xml
    lila_evidence=defaultdict(set)
    lila_ids=defaultdict(set)
    for k,i,p in db.execute("""SELECT DISTINCT l.search_key,l.id,p.value FROM (SELECT id,search_key FROM lila.label UNION SELECT id,search_key FROM lila.written) l
      JOIN lila.pos p ON p.id=l.id WHERE l.search_key IS NOT NULL"""):
        lila_ids[k].add(i)
        lila_evidence[k].add(normalize_pos(p) or '?')
    morph=defaultdict(set)
    for k,p in db.execute("SELECT search_key,pos FROM morphology_lexeme WHERE search_key IS NOT NULL"):
        morph[k].add(normalize_pos(p) or '?')
    known=defaultdict(set)
    multiplicity=Counter()
    for eid,lemma,k,p in rows:
        if eid in source:multiplicity[k]+=1
        if not unknown(p):
            x=normalize_pos(p)
            if x:known[k].add(x)
    db.execute("""CREATE TABLE IF NOT EXISTS pos_enrichment(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),
      old_pos TEXT,new_pos TEXT NOT NULL,method TEXT NOT NULL,evidence TEXT NOT NULL)""")
    counts=Counter()
    unresolved=[]
    for eid,lemma,k,p in rows:
        if not unknown(p):continue
        d=source.get(eid,set()); l=lila_evidence[k]; m=morph[k]; e=known[k]
        h=headers.get(eid,set())
        chosen=None;method=None
        if len(d)==1:
            chosen=next(iter(d));method='TEI_EXPLICIT'
        elif not d and multiplicity[k]==1:
            # Require two independent agreeing sources; never resolve a conflicting homonym.
            sets=[x for x in (l,m,e) if x]
            if len(sets)>=2 and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='CONCORDANT_CANDIDATE'
        if not chosen and not d and len(h)==1:
            candidate=next(iter(h))
            # Header grammar is source-specific; conflicting external evidence is retained for review.
            if all(not x or candidate in x or x=={'?'} for x in (l,m,e)):
                chosen=candidate;method='HEADER_INFERRED'
        if not chosen and not d and not h and multiplicity[k]==1:
            sets=[x for x in (l,m,e) if x]
            if sets and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='UNAMBIGUOUS_KEY_CANDIDATE'
        # Third pass: use the entry-specific head and source-category intersections.
        extra,suffix=residual_evidence(residual[eid],lemma) if not chosen and eid in residual else (set(),set())
        if not chosen and not d and len(extra)==1:
            candidate=next(iter(extra))
            if all(not x or candidate in x or x=={'?'} for x in (h,l,m,e)):
                chosen=candidate;method='RESIDUAL_HEADER_CANDIDATE'
        if not chosen and not d and multiplicity[k]==1:
            sets=[x-{'?'} for x in (h,l,m,e,extra) if x-{'?'}]
            overlap=set.intersection(*sets) if sets else set()
            if len(sets)>=2 and len(overlap)==1:
                chosen=next(iter(overlap));method='RESIDUAL_INTERSECTION_CANDIDATE'
            elif len(overlap & suffix)==1 and len(sets)>=1:
                chosen=next(iter(overlap & suffix));method='RESIDUAL_SUFFIX_SUPPORTED'
        if chosen:
            evidence=json.dumps({'tei':sorted(d),'header':sorted(h),'residual_header':sorted(extra),'suffix':sorted(suffix),'lila':sorted(l),'lila_ids':len(lila_ids[k]),'morphology':sorted(m),'existing':sorted(e)},ensure_ascii=False)
            db.execute("UPDATE entry SET pos=? WHERE id=?",(chosen,eid))
            db.execute("INSERT INTO pos_enrichment VALUES(?,?,?,?,?)",(eid,p,chosen,method,evidence))
            counts[method]+=1
        else:
            counts['UNRESOLVED']+=1
            unresolved.append({'entry_id':eid,'lemma':lemma,'key':k,'tei':sorted(d),'lila':sorted(l),'morphology':sorted(m),'existing':sorted(e),'source_homonyms':multiplicity[k]})
    assert before==sum(counts.values())
    return {'unknown_before':before,'unknown_after':counts['UNRESOLVED'],'methods':dict(counts),'unresolved':unresolved,'reverse_before':reverse_before,'reverse_after':reverse_audit(db)}
def main():
    p=argparse.ArgumentParser()
    for n in ('db','evidence','report'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    assert direct_pos('<entry><gramGrp><pos>adj.</pos></gramGrp><sense><pos>noun</pos></sense></entry>')=={'aggettivo'}
    assert direct_pos('<entry><sense><pos>verb</pos></sense></entry>')==set()
    assert header_evidence('<entry><orth>amo</orth>, <pos>v. a.</pos><sense>noun</sense></entry>')=={'verbo'}
    with sqlite3.connect(a.db) as db:
        queries={'entries':'SELECT id,lemma,search_key,review_status FROM entry ORDER BY id',
                 'senses':'SELECT * FROM sense ORDER BY id','translations':'SELECT * FROM sense_text ORDER BY id',
                 'forms':'SELECT * FROM morphology_form ORDER BY id'}
        before={k:digest(db,q) for k,q in queries.items()}
        result=classify(db,a.evidence/'ls.sqlite',a.evidence/'lila.sqlite')
        assert before=={k:digest(db,q) for k,q in queries.items()}
        db.execute("UPDATE build_metadata SET value='b120-pos-enriched' WHERE key='demo_version'")
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        db.commit()
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='unresolved'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
,k):suffix.add('sostantivo')
    if re.search(r'(?:bilis|osus|ivus|icus|alis|aris|ensis)
    result={}
    for word in ('casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare'):
        q="""SELECT DISTINCT e.id,e.lemma,e.pos FROM entry e JOIN sense s ON s.entry_id=e.id
             JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0"""
        rows=db.execute(q,(word,)).fetchall()
        result[word]={'results':len(rows),'unknown':sum(not r[2] or r[2].lower()=='unknown' for r in rows)}
    return result

def digest(db, query):
    h=hashlib.sha256()
    for r in db.execute(query):
        h.update(json.dumps(r,ensure_ascii=False,separators=(',',':')).encode());h.update(b'\n')
    return h.hexdigest()
def classify(db, ls, lila):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("ATTACH DATABASE ? AS ls",(ls.resolve().as_uri()+'?mode=ro',))
    db.execute("ATTACH DATABASE ? AS lila",(lila.resolve().as_uri()+'?mode=ro',))
    rows=db.execute("SELECT id,lemma,search_key,pos FROM entry ORDER BY id").fetchall()
    unknown=lambda p:p is None or not p.strip() or p.strip().lower()=='unknown'
    before=sum(unknown(r[3]) for r in rows)
    # All source locators, not spelling-based merges.
    source={}
    headers={}
    reverse_before=reverse_audit(db)
    for eid,xml in db.execute("""SELECT es.entry_id,r.source_xml FROM entry_source es
      JOIN source_document d ON d.id=es.document_id AND d.source_key='perseus-ls'
      JOIN ls.entry_source ss ON ss.locator=es.locator JOIN ls.tei_entry_raw r ON r.entry_id=ss.entry_id"""):
        source[eid]=direct_pos(xml)
        headers[eid]=header_evidence(xml)
    lila_evidence=defaultdict(set)
    lila_ids=defaultdict(set)
    for k,i,p in db.execute("""SELECT DISTINCT l.search_key,l.id,p.value FROM (SELECT id,search_key FROM lila.label UNION SELECT id,search_key FROM lila.written) l
      JOIN lila.pos p ON p.id=l.id WHERE l.search_key IS NOT NULL"""):
        lila_ids[k].add(i)
        lila_evidence[k].add(normalize_pos(p) or '?')
    morph=defaultdict(set)
    for k,p in db.execute("SELECT search_key,pos FROM morphology_lexeme WHERE search_key IS NOT NULL"):
        morph[k].add(normalize_pos(p) or '?')
    known=defaultdict(set)
    multiplicity=Counter()
    for eid,lemma,k,p in rows:
        if eid in source:multiplicity[k]+=1
        if not unknown(p):
            x=normalize_pos(p)
            if x:known[k].add(x)
    db.execute("""CREATE TABLE IF NOT EXISTS pos_enrichment(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),
      old_pos TEXT,new_pos TEXT NOT NULL,method TEXT NOT NULL,evidence TEXT NOT NULL)""")
    counts=Counter()
    unresolved=[]
    for eid,lemma,k,p in rows:
        if not unknown(p):continue
        d=source.get(eid,set()); l=lila_evidence[k]; m=morph[k]; e=known[k]
        h=headers.get(eid,set())
        chosen=None;method=None
        if len(d)==1:
            chosen=next(iter(d));method='TEI_EXPLICIT'
        elif not d and multiplicity[k]==1:
            # Require two independent agreeing sources; never resolve a conflicting homonym.
            sets=[x for x in (l,m,e) if x]
            if len(sets)>=2 and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='CONCORDANT_CANDIDATE'
        if not chosen and not d and len(h)==1:
            candidate=next(iter(h))
            # Header grammar is source-specific; conflicting external evidence is retained for review.
            if all(not x or candidate in x or x=={'?'} for x in (l,m,e)):
                chosen=candidate;method='HEADER_INFERRED'
        if not chosen and not d and not h and multiplicity[k]==1:
            sets=[x for x in (l,m,e) if x]
            if sets and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='UNAMBIGUOUS_KEY_CANDIDATE'
        if chosen:
            evidence=json.dumps({'tei':sorted(d),'header':sorted(h),'lila':sorted(l),'lila_ids':len(lila_ids[k]),'morphology':sorted(m),'existing':sorted(e)},ensure_ascii=False)
            db.execute("UPDATE entry SET pos=? WHERE id=?",(chosen,eid))
            db.execute("INSERT INTO pos_enrichment VALUES(?,?,?,?,?)",(eid,p,chosen,method,evidence))
            counts[method]+=1
        else:
            counts['UNRESOLVED']+=1
            unresolved.append({'entry_id':eid,'lemma':lemma,'key':k,'tei':sorted(d),'lila':sorted(l),'morphology':sorted(m),'existing':sorted(e),'source_homonyms':multiplicity[k]})
    assert before==sum(counts.values())
    return {'unknown_before':before,'unknown_after':counts['UNRESOLVED'],'methods':dict(counts),'unresolved':unresolved,'reverse_before':reverse_before,'reverse_after':reverse_audit(db)}
def main():
    p=argparse.ArgumentParser()
    for n in ('db','evidence','report'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    assert direct_pos('<entry><gramGrp><pos>adj.</pos></gramGrp><sense><pos>noun</pos></sense></entry>')=={'aggettivo'}
    assert direct_pos('<entry><sense><pos>verb</pos></sense></entry>')==set()
    assert header_evidence('<entry><orth>amo</orth>, <pos>v. a.</pos><sense>noun</sense></entry>')=={'verbo'}
    with sqlite3.connect(a.db) as db:
        queries={'entries':'SELECT id,lemma,search_key,review_status FROM entry ORDER BY id',
                 'senses':'SELECT * FROM sense ORDER BY id','translations':'SELECT * FROM sense_text ORDER BY id',
                 'forms':'SELECT * FROM morphology_form ORDER BY id'}
        before={k:digest(db,q) for k,q in queries.items()}
        result=classify(db,a.evidence/'ls.sqlite',a.evidence/'lila.sqlite')
        assert before=={k:digest(db,q) for k,q in queries.items()}
        db.execute("UPDATE build_metadata SET value='b110-pos-enriched' WHERE key='demo_version'")
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        db.commit()
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='unresolved'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
,k):suffix.add('aggettivo')
    if re.search(r'(?:iter|tim)
    result={}
    for word in ('casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare'):
        q="""SELECT DISTINCT e.id,e.lemma,e.pos FROM entry e JOIN sense s ON s.entry_id=e.id
             JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0"""
        rows=db.execute(q,(word,)).fetchall()
        result[word]={'results':len(rows),'unknown':sum(not r[2] or r[2].lower()=='unknown' for r in rows)}
    return result

def digest(db, query):
    h=hashlib.sha256()
    for r in db.execute(query):
        h.update(json.dumps(r,ensure_ascii=False,separators=(',',':')).encode());h.update(b'\n')
    return h.hexdigest()
def classify(db, ls, lila):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("ATTACH DATABASE ? AS ls",(ls.resolve().as_uri()+'?mode=ro',))
    db.execute("ATTACH DATABASE ? AS lila",(lila.resolve().as_uri()+'?mode=ro',))
    rows=db.execute("SELECT id,lemma,search_key,pos FROM entry ORDER BY id").fetchall()
    unknown=lambda p:p is None or not p.strip() or p.strip().lower()=='unknown'
    before=sum(unknown(r[3]) for r in rows)
    # All source locators, not spelling-based merges.
    source={}
    headers={}
    reverse_before=reverse_audit(db)
    for eid,xml in db.execute("""SELECT es.entry_id,r.source_xml FROM entry_source es
      JOIN source_document d ON d.id=es.document_id AND d.source_key='perseus-ls'
      JOIN ls.entry_source ss ON ss.locator=es.locator JOIN ls.tei_entry_raw r ON r.entry_id=ss.entry_id"""):
        source[eid]=direct_pos(xml)
        headers[eid]=header_evidence(xml)
    lila_evidence=defaultdict(set)
    lila_ids=defaultdict(set)
    for k,i,p in db.execute("""SELECT DISTINCT l.search_key,l.id,p.value FROM (SELECT id,search_key FROM lila.label UNION SELECT id,search_key FROM lila.written) l
      JOIN lila.pos p ON p.id=l.id WHERE l.search_key IS NOT NULL"""):
        lila_ids[k].add(i)
        lila_evidence[k].add(normalize_pos(p) or '?')
    morph=defaultdict(set)
    for k,p in db.execute("SELECT search_key,pos FROM morphology_lexeme WHERE search_key IS NOT NULL"):
        morph[k].add(normalize_pos(p) or '?')
    known=defaultdict(set)
    multiplicity=Counter()
    for eid,lemma,k,p in rows:
        if eid in source:multiplicity[k]+=1
        if not unknown(p):
            x=normalize_pos(p)
            if x:known[k].add(x)
    db.execute("""CREATE TABLE IF NOT EXISTS pos_enrichment(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),
      old_pos TEXT,new_pos TEXT NOT NULL,method TEXT NOT NULL,evidence TEXT NOT NULL)""")
    counts=Counter()
    unresolved=[]
    for eid,lemma,k,p in rows:
        if not unknown(p):continue
        d=source.get(eid,set()); l=lila_evidence[k]; m=morph[k]; e=known[k]
        h=headers.get(eid,set())
        chosen=None;method=None
        if len(d)==1:
            chosen=next(iter(d));method='TEI_EXPLICIT'
        elif not d and multiplicity[k]==1:
            # Require two independent agreeing sources; never resolve a conflicting homonym.
            sets=[x for x in (l,m,e) if x]
            if len(sets)>=2 and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='CONCORDANT_CANDIDATE'
        if not chosen and not d and len(h)==1:
            candidate=next(iter(h))
            # Header grammar is source-specific; conflicting external evidence is retained for review.
            if all(not x or candidate in x or x=={'?'} for x in (l,m,e)):
                chosen=candidate;method='HEADER_INFERRED'
        if not chosen and not d and not h and multiplicity[k]==1:
            sets=[x for x in (l,m,e) if x]
            if sets and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='UNAMBIGUOUS_KEY_CANDIDATE'
        if chosen:
            evidence=json.dumps({'tei':sorted(d),'header':sorted(h),'lila':sorted(l),'lila_ids':len(lila_ids[k]),'morphology':sorted(m),'existing':sorted(e)},ensure_ascii=False)
            db.execute("UPDATE entry SET pos=? WHERE id=?",(chosen,eid))
            db.execute("INSERT INTO pos_enrichment VALUES(?,?,?,?,?)",(eid,p,chosen,method,evidence))
            counts[method]+=1
        else:
            counts['UNRESOLVED']+=1
            unresolved.append({'entry_id':eid,'lemma':lemma,'key':k,'tei':sorted(d),'lila':sorted(l),'morphology':sorted(m),'existing':sorted(e),'source_homonyms':multiplicity[k]})
    assert before==sum(counts.values())
    return {'unknown_before':before,'unknown_after':counts['UNRESOLVED'],'methods':dict(counts),'unresolved':unresolved,'reverse_before':reverse_before,'reverse_after':reverse_audit(db)}
def main():
    p=argparse.ArgumentParser()
    for n in ('db','evidence','report'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    assert direct_pos('<entry><gramGrp><pos>adj.</pos></gramGrp><sense><pos>noun</pos></sense></entry>')=={'aggettivo'}
    assert direct_pos('<entry><sense><pos>verb</pos></sense></entry>')==set()
    assert header_evidence('<entry><orth>amo</orth>, <pos>v. a.</pos><sense>noun</sense></entry>')=={'verbo'}
    with sqlite3.connect(a.db) as db:
        queries={'entries':'SELECT id,lemma,search_key,review_status FROM entry ORDER BY id',
                 'senses':'SELECT * FROM sense ORDER BY id','translations':'SELECT * FROM sense_text ORDER BY id',
                 'forms':'SELECT * FROM morphology_form ORDER BY id'}
        before={k:digest(db,q) for k,q in queries.items()}
        result=classify(db,a.evidence/'ls.sqlite',a.evidence/'lila.sqlite')
        assert before=={k:digest(db,q) for k,q in queries.items()}
        db.execute("UPDATE build_metadata SET value='b110-pos-enriched' WHERE key='demo_version'")
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        db.commit()
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='unresolved'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
,k):suffix.add('avverbio')
    return out,suffix

def reverse_audit(db):
    result={}
    for word in ('casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare'):
        q="""SELECT DISTINCT e.id,e.lemma,e.pos FROM entry e JOIN sense s ON s.entry_id=e.id
             JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0"""
        rows=db.execute(q,(word,)).fetchall()
        result[word]={'results':len(rows),'unknown':sum(not r[2] or r[2].lower()=='unknown' for r in rows)}
    return result

def digest(db, query):
    h=hashlib.sha256()
    for r in db.execute(query):
        h.update(json.dumps(r,ensure_ascii=False,separators=(',',':')).encode());h.update(b'\n')
    return h.hexdigest()
def classify(db, ls, lila):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("ATTACH DATABASE ? AS ls",(ls.resolve().as_uri()+'?mode=ro',))
    db.execute("ATTACH DATABASE ? AS lila",(lila.resolve().as_uri()+'?mode=ro',))
    rows=db.execute("SELECT id,lemma,search_key,pos FROM entry ORDER BY id").fetchall()
    unknown=lambda p:p is None or not p.strip() or p.strip().lower()=='unknown'
    before=sum(unknown(r[3]) for r in rows)
    # All source locators, not spelling-based merges.
    source={}
    headers={}
    reverse_before=reverse_audit(db)
    for eid,xml in db.execute("""SELECT es.entry_id,r.source_xml FROM entry_source es
      JOIN source_document d ON d.id=es.document_id AND d.source_key='perseus-ls'
      JOIN ls.entry_source ss ON ss.locator=es.locator JOIN ls.tei_entry_raw r ON r.entry_id=ss.entry_id"""):
        source[eid]=direct_pos(xml)
        headers[eid]=header_evidence(xml)
    lila_evidence=defaultdict(set)
    lila_ids=defaultdict(set)
    for k,i,p in db.execute("""SELECT DISTINCT l.search_key,l.id,p.value FROM (SELECT id,search_key FROM lila.label UNION SELECT id,search_key FROM lila.written) l
      JOIN lila.pos p ON p.id=l.id WHERE l.search_key IS NOT NULL"""):
        lila_ids[k].add(i)
        lila_evidence[k].add(normalize_pos(p) or '?')
    morph=defaultdict(set)
    for k,p in db.execute("SELECT search_key,pos FROM morphology_lexeme WHERE search_key IS NOT NULL"):
        morph[k].add(normalize_pos(p) or '?')
    known=defaultdict(set)
    multiplicity=Counter()
    for eid,lemma,k,p in rows:
        if eid in source:multiplicity[k]+=1
        if not unknown(p):
            x=normalize_pos(p)
            if x:known[k].add(x)
    db.execute("""CREATE TABLE IF NOT EXISTS pos_enrichment(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),
      old_pos TEXT,new_pos TEXT NOT NULL,method TEXT NOT NULL,evidence TEXT NOT NULL)""")
    counts=Counter()
    unresolved=[]
    for eid,lemma,k,p in rows:
        if not unknown(p):continue
        d=source.get(eid,set()); l=lila_evidence[k]; m=morph[k]; e=known[k]
        h=headers.get(eid,set())
        chosen=None;method=None
        if len(d)==1:
            chosen=next(iter(d));method='TEI_EXPLICIT'
        elif not d and multiplicity[k]==1:
            # Require two independent agreeing sources; never resolve a conflicting homonym.
            sets=[x for x in (l,m,e) if x]
            if len(sets)>=2 and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='CONCORDANT_CANDIDATE'
        if not chosen and not d and len(h)==1:
            candidate=next(iter(h))
            # Header grammar is source-specific; conflicting external evidence is retained for review.
            if all(not x or candidate in x or x=={'?'} for x in (l,m,e)):
                chosen=candidate;method='HEADER_INFERRED'
        if not chosen and not d and not h and multiplicity[k]==1:
            sets=[x for x in (l,m,e) if x]
            if sets and all(len(x)==1 and '?' not in x for x in sets) and len(set.union(*sets))==1:
                chosen=next(iter(sets[0]));method='UNAMBIGUOUS_KEY_CANDIDATE'
        if chosen:
            evidence=json.dumps({'tei':sorted(d),'header':sorted(h),'lila':sorted(l),'lila_ids':len(lila_ids[k]),'morphology':sorted(m),'existing':sorted(e)},ensure_ascii=False)
            db.execute("UPDATE entry SET pos=? WHERE id=?",(chosen,eid))
            db.execute("INSERT INTO pos_enrichment VALUES(?,?,?,?,?)",(eid,p,chosen,method,evidence))
            counts[method]+=1
        else:
            counts['UNRESOLVED']+=1
            unresolved.append({'entry_id':eid,'lemma':lemma,'key':k,'tei':sorted(d),'lila':sorted(l),'morphology':sorted(m),'existing':sorted(e),'source_homonyms':multiplicity[k]})
    assert before==sum(counts.values())
    return {'unknown_before':before,'unknown_after':counts['UNRESOLVED'],'methods':dict(counts),'unresolved':unresolved,'reverse_before':reverse_before,'reverse_after':reverse_audit(db)}
def main():
    p=argparse.ArgumentParser()
    for n in ('db','evidence','report'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    assert direct_pos('<entry><gramGrp><pos>adj.</pos></gramGrp><sense><pos>noun</pos></sense></entry>')=={'aggettivo'}
    assert direct_pos('<entry><sense><pos>verb</pos></sense></entry>')==set()
    assert header_evidence('<entry><orth>amo</orth>, <pos>v. a.</pos><sense>noun</sense></entry>')=={'verbo'}
    with sqlite3.connect(a.db) as db:
        queries={'entries':'SELECT id,lemma,search_key,review_status FROM entry ORDER BY id',
                 'senses':'SELECT * FROM sense ORDER BY id','translations':'SELECT * FROM sense_text ORDER BY id',
                 'forms':'SELECT * FROM morphology_form ORDER BY id'}
        before={k:digest(db,q) for k,q in queries.items()}
        result=classify(db,a.evidence/'ls.sqlite',a.evidence/'lila.sqlite')
        assert before=={k:digest(db,q) for k,q in queries.items()}
        db.execute("UPDATE build_metadata SET value='b110-pos-enriched' WHERE key='demo_version'")
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        db.commit()
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='unresolved'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
