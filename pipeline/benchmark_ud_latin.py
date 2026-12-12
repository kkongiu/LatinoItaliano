#!/usr/bin/env python3
"""N01/N02: offline reproducible UD Latin baselines; no training text exported."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unicodedata
import urllib.request

def normal(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c)).replace("j","i").replace("v","u")

def read(path):
    sentences=[]; current=[]
    for line in path.read_text(encoding="utf-8").splitlines()+[""]:
        if not line.strip():
            if current: sentences.append(current);current=[]
            continue
        if line.startswith("#"):continue
        row=line.split("\t")
        if len(row)!=10:raise ValueError("Invalid CoNLL-U")
        if not row[0].isdigit():continue
        current.append((row[1],row[2],row[3],row[5]))
    return sentences

def mode(c):
    return sorted(c,key=lambda v:(-c[v],v))[0]

def train(sentences):
    exact=defaultdict(Counter); suffix=defaultdict(Counter); overall=Counter(); lemmas=defaultdict(Counter)
    for sent in sentences:
        for form,lemma,pos,feat in sent:
            if pos in ("_","PUNCT","SYM"):continue
            k=normal(form);label=(pos,feat)
            exact[k][label]+=1;overall[label]+=1
            if lemma!="_":lemmas[k][normal(lemma)]+=1
            for n in range(1,min(4,len(k))+1):suffix[k[-n:]][label]+=1
    if not overall:raise ValueError("empty train")
    return exact,suffix,overall,lemmas

def eval_model(model,sentences):
    exact,suffix,overall,lemmas=model
    counts=Counter();by_pos=defaultdict(Counter);feature_counts=defaultdict(Counter)
    fallback=mode(overall)
    for sent in sentences:
        for form,lemma,pos,feat in sent:
            if pos in ("_","PUNCT","SYM"):continue
            k=normal(form);truth=(pos,feat);counts["tokens"]+=1
            by_pos[pos]["tokens"]+=1
            known=k in exact
            if known:counts["seen_form"]+=1
            else:counts["unseen_form"]+=1
            if lemma!="_":
                counts["lemma_eligible"]+=1
                choices=lemmas.get(k,Counter())
                if normal(lemma) in choices:counts["lemma_recall"]+=1
                if choices and mode(choices)==normal(lemma):counts["lemma_top1"]+=1
            m=exact.get(k)
            base=mode(m) if m else fallback
            backoff=m or next((suffix[k[-n:]] for n in range(min(4,len(k)),0,-1) if k[-n:] in suffix),overall)
            ranking=sorted(backoff,key=lambda x:(-backoff[x],x));pred=ranking[0]
            for prefix,out in (("majority",base),("suffix",pred)):
                if out[0]==pos:counts[prefix+"_upos_correct"]+=1
                if out==truth:
                    counts[prefix+"_joint_correct"]+=1
                    by_pos[pos][prefix+"_joint_correct"]+=1
                    if not known:counts[prefix+"_unseen_joint_correct"]+=1
            if truth in ranking[:3]:counts["suffix_joint_top3"]+=1
            # Conditional on known gold feature. Report missing predictions as incorrect.
            features=lambda v:dict(x.split("=",1) for x in v.split("|") if "=" in x)
            gold=features(feat);got=features(pred[1])
            for name,val in gold.items():
                feature_counts[name]["gold_tokens"]+=1
                if got.get(name)==val:feature_counts[name]["correct"]+=1
    return {"counts":dict(counts),"by_upos":{k:dict(v) for k,v in sorted(by_pos.items())},
            "features_given_gold":{k:dict(v) for k,v in sorted(feature_counts.items())}}

def sentence_hash(s):
    return hashlib.sha256(" ".join(normal(t[0]) for t in s).encode()).hexdigest()

def acquire(url,path):
    with urllib.request.urlopen(url,timeout=60) as r: data=r.read()
    path.write_bytes(data)
    return {"url":url,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true");p.add_argument("--output",type=Path)
    p.add_argument("--tag",default="r2.17")
    args=p.parse_args()
    if args.self_test:
        train_s=[[("rosa","rosa","NOUN","Case=Nom|Number=Sing")],[("puella","puella","NOUN","Case=Nom|Number=Sing")]]
        r=eval_model(train(train_s),[[("rosa","rosa","NOUN","Case=Nom|Number=Sing"),("stella","stella","NOUN","Case=Nom|Number=Sing")]])
        assert r["counts"]["tokens"]==2 and r["counts"]["seen_form"]==1
        assert r["counts"]["suffix_joint_correct"]==2 and r["counts"]["lemma_recall"]==1
        print("UD baseline fixture PASS");return
    if not args.output:p.error("--output required")
    report={"release":args.tag,"purpose":"development benchmark; not independent acceptance test","treebanks":{}}
    with tempfile.TemporaryDirectory() as d:
        for treebank,short in [("Perseus","perseus"),("PROIEL","proiel"),("CIRCSE","circse")]:
            base=f"https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-{treebank}/{args.tag}/"
            meta={};splits={}
            try:
                for split in (("train","test") if treebank=="Perseus" else ("train","dev","test")):
                    f=Path(d)/f"{short}-{split}.conllu"
                    meta[split]=acquire(base+f"la_{short}-ud-{split}.conllu",f)
                    splits[split]=read(f)
                # Record actual license text hash but not redistribute corpus.
                f=Path(d)/f"{short}-license"
                meta["license"]=acquire(base+"LICENSE.txt",f)
                meta["license"]["first_lines"]=f.read_text(encoding="utf-8").splitlines()[:3]
            except Exception as e:
                report["treebanks"][treebank]={"status":"acquisition_failed","error":str(e),"sources":meta}
                continue
            train_s=splits["train"];train_hash={sentence_hash(s) for s in train_s}
            dev_hash={sentence_hash(s) for s in splits.get("dev",[])}
            kept={split:[s for s in splits[split] if sentence_hash(s) not in (train_hash|(dev_hash if split=="test" else set()))] for split in ("dev","test") if split in splits}
            t=time.perf_counter();model=train(train_s);elapsed=time.perf_counter()-t
            report["treebanks"][treebank]={"status":"measured","sources":meta,
                "sentences":{k:len(v) for k,v in splits.items()},
                "removed_exact_normalized_sentence_overlap":{k:len(splits[k])-len(v) for k,v in kept.items()},
                "train_seconds":elapsed,"unique_train_forms":len(model[0]),
                "evaluation":{k:eval_model(model,v) for k,v in kept.items()}}
    if not any(x["status"]=="measured" for x in report["treebanks"].values()):raise RuntimeError("no treebank measured")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n")
    # Keep logs compact; detailed metrics are in artifact.
    for k,v in report["treebanks"].items():
        print(json.dumps({"treebank":k,"status":v["status"],"error":v.get("error"),"sentences":v.get("sentences"),"overlap_removed":v.get("removed_exact_normalized_sentence_overlap"),"evaluation":{s:x["counts"] for s,x in v.get("evaluation",{}).items()},"license":v.get("sources",{}).get("license")},ensure_ascii=False))
if __name__=="__main__":main()
