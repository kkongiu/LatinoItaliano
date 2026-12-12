#!/usr/bin/env python3
"""Measure per-feature and joint recall from Whitaker analyses with explicit mappings.
Do not infer tense/aspect equivalence or assign features to other analyses."""
import argparse,json,re,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from audit_tei_ocr import fetch,metadata
from audit_generated_forms import norm
from run_whitaker_comparison import install,head_candidate

MAP={
 "Case":{"NOM":"Nom","VOC":"Voc","GEN":"Gen","DAT":"Dat","ACC":"Acc","ABL":"Abl","LOC":"Loc"},
 "Number":{"S":"Sing","P":"Plur"},
 "Gender":{"M":"Masc","F":"Fem","N":"Neut"},
 "Degree":{"POS":"Pos","COMP":"Cmp","SUPER":"Sup"},
 "Person":{"1":"1","2":"2","3":"3"},
 "Mood":{"IND":"Ind","SUB":"Sub","IMP":"Imp"},
 "Voice":{"ACTIVE":"Act","PASSIVE":"Pass"},
}
FEATURES=set(MAP)|{"VerbForm"}
def map_features(infl):
    result={}
    for k,v in infl.features.items():
        name=v.name
        if k in MAP and name in MAP[k]:result[k]=MAP[k][name]
        if k=="Mood":
            if name in {"IND","SUB","IMP"}:result["VerbForm"]="Fin"
            elif name=="INF":result["VerbForm"]="Inf"
            elif name=="PPL":result["VerbForm"]="Part"
    if infl.wordType.name=="VPAR":result["VerbForm"]="Part"
    return result

def esse_index(records):
    # The upstream module explicitly represents inflections of esse.
    # Only use a unique verbal inflection that matches its source row exactly.
    return {(norm(r["orth"]),tuple(r["form"])) for r in records if r.get("pos")=="V"}

def improved_head(lexeme,infl,finder,esse):
    base=head_candidate(lexeme,finder)
    if base:return base
    if lexeme.wordType.name=="ADV" and lexeme.roots and re.fullmatch("[a-z]+",norm(lexeme.roots[0])):
        return norm(lexeme.roots[0])
    if lexeme.id==0 and lexeme.wordType.name=="V" and infl.wordType.name=="V" and not infl.affix:
        keys=("Tense","Voice","Mood","Person","Number")
        if all(k in infl.features for k in keys):
            signature=(norm(infl.stem),tuple(infl.features[k].name for k in keys))
            if signature in esse:return "sum"
    return None

def gold_rows(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):continue
        r=line.split("\t")
        if len(r)!=10:raise ValueError("invalid CoNLL-U")
        if not r[0].isdigit() or r[2]=="_" or r[3] in {"_","PUNCT","SYM"}:continue
        feat={k:set(v.split(",")) for k,v in (s.split("=",1) for s in r[5].split("|") if "=" in s)}
        yield norm(r[1]),norm(r[2]),r[3],feat

def evaluate(rows,analyses):
    overall=Counter();per=defaultdict(Counter);excluded=Counter();by_pos=defaultdict(Counter)
    for f,truth,pos,feats in rows:
        overall["tokens"]+=1
        candidates=analyses.get(f,[])
        matching=[a for lemma,a in candidates if lemma==truth]
        overall["lemma_recalled"]+=bool(matching)
        target={k:v for k,v in feats.items() if k in FEATURES}
        excluded.update(k for k in feats if k not in FEATURES)
        if not target:continue
        overall["tokens_with_mapped_gold_features"]+=1
        overall["mapped_tokens_with_lemma"]+=bool(matching)
        by_pos[pos]["mapped_tokens"]+=1
        joint=any(all(a.get(k) in vals for k,vals in target.items()) for a in matching)
        overall["joint_recalled"]+=joint
        by_pos[pos]["joint_recalled"]+=joint
        for k,vals in target.items():
            c=per[k];c["gold_slots"]+=1
            c["lemma_recalled"]+=bool(matching)
            c["candidate_has_feature"]+=any(k in a for a in matching)
            c["gold_recalled"]+=any(a.get(k) in vals for a in matching)
    return {"overall":dict(overall),"features":{k:dict(v) for k,v in sorted(per.items())},
        "unmapped_gold_feature_slots":dict(excluded),"by_pos":{k:dict(v) for k,v in by_pos.items()}}

def main():
    p=argparse.ArgumentParser();p.add_argument("--adapter",choices=("v1","v2"),default="v1");args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);parser,finder,source=install(folder)
        gold={};snapshots={}
        for tb,short in [("CIRCSE","circse"),("PROIEL","proiel"),("Perseus","perseus"),("UDante","udante")]:
            url=f"https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-{tb}/r2.17/la_{short}-ud-test.conllu"
            path=folder/(short+".conllu");fetch(url,path)
            gold[tb]=list(gold_rows(path));snapshots[tb]=metadata(path)
        from whitakers_words.data.esse import esse
        sum_index=esse_index(esse)
        words={f for rows in gold.values() for f,_,_,_ in rows if re.fullmatch("[a-z]+",f) and len(f)<=100}
        index=defaultdict(list);errors=Counter();recognized=0
        for word in sorted(words):
            try:analyses=parser.parse(word).get_analyses()
            except (KeyError,IndexError,ValueError,TypeError) as e:
                errors[type(e).__name__]+=1;continue
            recognized+=bool(analyses)
            for a in analyses:
                for inf in a.inflections:
                    lemma=(improved_head(a.lexeme,inf,finder,sum_index) if args.adapter=="v2" else head_candidate(a.lexeme,finder))
                    if lemma:index[word].append((lemma,map_features(inf)))
        print(json.dumps({"adapter":args.adapter,"source":source,"snapshots":snapshots,"types":len(words),"recognized_types":recognized,"parse_errors":dict(errors),
            "evaluation":{tb:evaluate(rows,index) for tb,rows in gold.items()},
            "limitations":"Per-feature recall requires correct normalized lemma; joint recall requires one single analysis supporting all selected gold slots. No POS equivalence required, no rank or precision metric. Tense/aspect and other unmapped features omitted. Unmapped values of selected fields are not silently excluded. V1 has no unique-lemma recovery; V2 only recognizes source-confirmed sum inflections and base adverbs. UDante is a new domain, not proven independent of source lexica. All tokens in denominator when applicable; only aggregate output."},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
