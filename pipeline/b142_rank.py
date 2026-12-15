import argparse,sqlite3,json,re,unicodedata,zipfile,statistics
from collections import defaultdict,Counter
from pathlib import Path
def key(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)).replace('v','u').replace('j','i')
def itkey(s):return unicodedata.normalize('NFC',s.lower().strip())
def main():
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--segments',required=True);p.add_argument('--benchmark',required=True);p.add_argument('--previous',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(a.db);lex=defaultdict(set);direct=defaultdict(set);inf=defaultdict(set)
 for eid,k in db.execute('select id,search_key from entry where id not in (select entry_id from app_morphology_entry)'):
  lex[key(k)].add(eid)
 for k,t in db.execute("select e.search_key,t.text from entry e join sense s on s.entry_id=e.id join sense_text t on t.sense_id=s.id where t.lang='it' and length(t.text)<=120"):
  for g in re.split(r'[,;/]',t):
   g=re.sub(r"^(?:il |lo |la |i |gli |le |un |uno |una |l')",'',itkey(g).strip(' .'))
   if re.fullmatch(r'[a-zàèéìòóù]+',g):direct[g].add(key(k))
 for surface,k in db.execute("select distinct f.search_key,e.search_key from app_morphology_lookup f join app_morphology_link l on l.paradigm_id=f.entry_id join entry e on e.id=l.entry_id where f.ud like '%VerbForm=Inf%'"):
  inf[key(surface)].add(key(k))
 conf=[('ni','m'),('m','ni'),('rn','m'),('m','rn'),('li','h'),('cl','d'),('d','cl')]
 def variants(w):
  for x,y in conf:
   for m in re.finditer(x,w):yield w[:m.start()]+y+w[m.end():]
 def classify(w,q):
  k=key(w)
  if k in lex:return [(k,'exact')]
  if k in inf and len(inf[k])==1:return [(next(iter(inf[k])),'unique_infinitive_candidate')]
  poss=set(variants(k))&direct[q]&lex.keys()
  if len(poss)==1:return [(next(iter(poss)),'ocr_reciprocal_candidate')]
  return []
 pos=defaultdict(set)
 for k,p in db.execute('select search_key,pos from entry union all select search_key,pos from morphology_lexeme'):
  if not k or not p:continue
  for group,labels in {'noun':('sostantivo','noun','nome proprio'),'verb':('verbo','verb'),'adj':('aggettivo','adjective'),'adv':('avverbio','adverb')}.items():
   if any(label in p.lower() for label in labels):pos[key(k)].add(group)
 index=defaultdict(dict);stats=Counter()
 for line in open(a.segments):
  r=json.loads(line);q=r['key'];active=True
  for seg in r['segments']:
   t=re.sub(r'(?<=\w)-\s+(?=\w)','',seg['text']).strip();kind=seg['kind']
   if kind in ('phrase_candidate','cross_reference_candidate'):active=False;continue
   if kind=='numbered_sense_candidate' or re.match(r'^\s*[1-9lI][)ì]',t):active=True
   if not active:continue
   t=re.sub(r'^\s*[1-9lI][)ì]\s*','',t)
   t=re.sub(r'^(?:verbo|sost\.|intr\.|trans\.),?\s*','',t)
   head=re.split(r'[({\[]',t,maxsplit=1)[0].strip(' .,:')
   parts=re.split(r'\s*;\s*|\s*,\s*',head)
   for part in parts:
    m=re.fullmatch(r'([A-Za-zÀ-ž]{2,30})(?:\s+e\s+\S.*)?',part.strip(' .'))
    if not m:continue
    w=m[1]
    for k,method in classify(w,q):
     if k==key(q):continue
     reciprocal=k in direct[q];stats[method]+=1
     evidence={'lemma':k,'surface':w,'method':method,'reciprocal':reciprocal,'page':r['page'],'offset':[seg['start'],seg['end']]}
     score=(reciprocal,method=='exact')
     old=index[q].get(k)
     if old is None or score>(old['reciprocal'],old['method']=='exact'):index[q][k]=evidence
 with zipfile.ZipFile(a.benchmark) as z:base=json.loads(z.read('benchmark-results.json'))
 previous=json.load(open(a.previous));gold={r['query']:{key(k) for k in r['gold']} for r in previous['pilot']}
 def unique(s):return list(dict.fromkeys(s))
 def metrics(l,g):
  n=len(set(l)&g);p=n/len(l) if l else 0;r=n/len(g);return {'precision':p,'recall':r,'f1':2*p*r/(p+r) if p+r else 0,'mrr':next((1/(i+1) for i,k in enumerate(l) if k in g),0)}
 pilot=[];coverage=Counter();examples={}; comparison=[]
 for r in base:
  if not r['reverse']:continue
  q=r['query']; hist=sorted(index[q].values(),key=lambda x:(not x['reciprocal'],x['method']!='exact'))
  baseline=unique(key(k) for k in r['lemmas']);histkeys=[x['lemma'] for x in hist]
  hybrid=unique([k for k in histkeys if k in direct[q]]+[k for k in baseline if k in direct[q]]+histkeys+baseline)
  old=hybrid[:];group=r['group']
  def compatibility(k):
   if group not in ('noun','verb','adj','adv'):return 0
   return 0 if group in pos[k] else 1 if not pos[k] else 2
  hybrid=sorted(hybrid,key=lambda k:compatibility(k)==2)
  comparison.append({'query':q,'group':group,'split':r['split'],'before':old[:5],'after':hybrid[:5],'before_incompatible':sum(compatibility(k)==2 for k in old[:5]),'after_incompatible':sum(compatibility(k)==2 for k in hybrid[:5]),'before_compatible':sum(compatibility(k)==0 for k in old[:5]),'after_compatible':sum(compatibility(k)==0 for k in hybrid[:5]),'before_unknown':sum(compatibility(k)==1 for k in old[:5]),'after_unknown':sum(compatibility(k)==1 for k in hybrid[:5])})
  coverage['queries']+=1;coverage['historical_hit']+=bool(hist);coverage['novel']+=bool(set(histkeys)-set(baseline))
  if q in gold:
   pilot.append({'query':q,'top5':hybrid[:5],'metrics':metrics(hybrid[:5],gold[q]),'before':metrics(old[:5],gold[q])});examples[q]=hist[:15]
 report={'counts':dict(stats),'keys_with_candidates':sum(bool(v) for v in index.values()),'unique_pairs':sum(len(v) for v in index.values()),'coverage':dict(coverage),'pilot_n':len(pilot),'macro_at5':{k:statistics.mean(r['metrics'][k] for r in pilot) for k in ['precision','recall','f1','mrr']},'pilot':pilot,'examples':examples,'status':'development_diagnostic_not_independent','automatic_ocr_changes':0,'comparison':comparison,'before_macro_at5':{k:statistics.mean(r['before'][k] for r in pilot) for k in ['precision','recall','f1','mrr']},'pos_source':'B088 entry and morphology_lexeme; query group supplied by benchmark, not predicted'}
 (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='examples'},indent=2))
if __name__=='__main__':main()
