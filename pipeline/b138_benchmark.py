import json,unicodedata,argparse,statistics
from pathlib import Path
def key(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)).replace('v','u').replace('j','i')
def unique(xs):return list(dict.fromkeys(key(x) for x in xs))
# Post-hoc diagnostic core sets, not independent dictionaries or exhaustive meanings.
CORE={'casa':['domus','aedes','domicilium','tectum','casa'],'amore':['amor','caritas','dilectio'],'guerra':['bellum'],'acqua':['aqua','unda','lympha'],'uomo':['homo','vir'],'donna':['femina','mulier'],'tempo':['tempus','aetas','spatium'],'terra':['terra','tellus','humus','solum'],'vedere':['video','aspicio','cerno'],'andare':['eo','vado','proficiscor']}
def metrics(r,g):
 a=set(r);g=set(g);n=len(a&g);p=n/len(a) if a else 0;rec=n/len(g);return {'precision':p,'recall':rec,'f1':2*p*rec/(p+rec) if p+rec else 0,'mrr':next((1/(i+1) for i,x in enumerate(r) if x in g),0)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',required=True);p.add_argument('--index',required=True);p.add_argument('--out',required=True);a=p.parse_args();idx=json.load(open(a.index));b=json.load(open(a.baseline));rev=[r for r in b if r['reverse']]; rows=[];pilot=[]
 for r in rev:
  q=r['query']; base=unique(r['lemmas']); hist=unique([v['key'] for v in idx.get(q,[])]);hybrid=unique(hist+base);rows.append({'query':q,'split':r['split'],'baseline':len(base),'historical':len(hist),'hybrid':len(hybrid),'new':len(set(hist)-set(base))})
  if q in CORE:
   g=unique(CORE[q]);pilot.append({'query':q,'gold':g,'baseline_top5':base[:5],'historical_top5':hist[:5],'hybrid_top5':hybrid[:5],'baseline':metrics(base[:5],g),'historical':metrics(hist[:5],g),'hybrid':metrics(hybrid[:5],g)})
 summ={arm:{m:statistics.mean(r[arm][m] for r in pilot) for m in ['precision','recall','f1','mrr']} for arm in ['baseline','historical','hybrid']}
 report={'baseline_queries':len(b),'reverse_queries':len(rev),'historical_hit_queries':sum(r['historical']>0 for r in rows),'new_candidate_queries':sum(r['new']>0 for r in rows),'pilot_n':len(pilot),'macro_at5':summ,'pilot':pilot,'queries':rows,'status':'post_hoc_diagnostic_not_independent_reference'};Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['pilot','queries']},indent=2))
if __name__=='__main__':main()
