import json,argparse
from pathlib import Path
# One analyst role-play per case, with explicit choices from B130 evidence.
# Not blinded: analyst knows reference; no causal estimate, no independent repetitions.
SUBMISSIONS={
'C1':('La ragazza porta l’acqua. La madre rimane nella capanna.',[0,0,0,0,0,0],[]),
'C2':('I soldati, quando videro i nemici, corsero verso il fiume.',[0,0,0,0,0],[]),
'C3':('Il comandante, conosciuto il progetto dei nemici, ordinò ai soldati di difendere il ponte.',[0,0,0,0,0,1,0,0],['cognito: glossa presente ma preceduta da abbreviazione spuria','pontem: scartato nome geografico']),
'S1':('Il contadino si affatica nel campo e il figlio aiuta il padre.',[1,0,0,0,0,0],['laborat: significato ricavato da glossa degradata; scartato frammento tecnico','agricola: scartato nome proprio']),
'S2':('Gli amici, sebbene la strada fosse lunga, si diressero verso la città prima della notte.',[1,0,0,0,0,0,0],['amici: scartato amicio']),
'U1':('La maestra racconta una favola [destinatario non risolto]; i ragazzi ascoltano lieti.',[0,None,0,0,0,0,0],['discipulis: nessun candidato','magistra: maestra è inferenza contestuale, non glossa esplicita']),
'U2':('Chi aiuta gli amici spesso viene aiutato dagli amici.',[0,0,0,0,1,0],['adiuvatur: glossa disponibile per adjuvo, passivo ricostruito grammaticalmente','amicis: scartato amicio'])}
def main():
 p=argparse.ArgumentParser();p.add_argument('--evidence',required=True);p.add_argument('--out',required=True);a=p.parse_args();rows=[]
 for c in json.load(open(a.evidence)):
  tr,indices,notes=SUBMISSIONS[c['id']];assert len(indices)==len(c['targets']);decisions=[]
  for t,i in zip(c['targets'],indices):
   assert i is None or 0<=i<len(t['choices'])
   decisions.append({'token':t['token'],'choice_index':i,'chosen_lemma':t['choices'][i]['lemma'] if i is not None else None})
  rows.append({'case_id':c['id'],'latin':c['latin'],'translation':tr,'decisions':decisions,'notes':notes})
 report={'status':'analyst_roleplay_nonblind','translations':len(rows),'unresolved_tokens':sum(d['choice_index'] is None for r in rows for d in r['decisions']),'independent_translations':0,'reference_control_completed':False,'cases':rows};Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2));print({k:v for k,v in report.items() if k!='cases'})
if __name__=='__main__':main()
