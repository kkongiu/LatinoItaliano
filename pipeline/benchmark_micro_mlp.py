#!/usr/bin/env python3
"""N03a: fixed small hashed-feature MLP feasibility, development-only, no weight exports."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
import time
import numpy as np
from benchmark_ud_latin import acquire, read, normal, sentence_hash, train, eval_model

D=1024
H=64
EPOCHS=8
SEED=61212
BATCH=128

def features(sent,i,context):
    w=normal(sent[i][0])
    f=["bias","w:"+w]
    for n in range(1,min(5,len(w))+1):
        f.extend(("s:"+w[-n:],"p:"+w[:n]))
    padded="^"+w+"$"
    f.extend("g:"+padded[j:j+3] for j in range(len(padded)-2))
    if context:
        for delta in (-2,-1,1,2):
            j=i+delta
            v=normal(sent[j][0]) if 0<=j<len(sent) else "#"
            f.append(f"c{delta}:w:{v}")
            for n in range(1,min(3,len(v))+1):
                f.append(f"c{delta}:s:{v[-n:]}")
    return sorted({int.from_bytes(hashlib.blake2s(v.encode(),digest_size=4).digest(),"little")%D for v in f})

def samples(sentences,labels,context):
    rows=[]; ys=[]
    for s in sentences:
        for i,t in enumerate(s):
            if t[2] in ("_","PUNCT","SYM"):continue
            rows.append(features(s,i,context));ys.append(labels.get((t[2],t[3]),-1))
    width=max(map(len,rows))
    x=np.full((len(rows),width),D,dtype=np.int32)
    for i,r in enumerate(rows): x[i,:len(r)]=r
    return x,np.array(ys,dtype=np.int32)

def dense(rows):
    x=np.zeros((len(rows),D+1),dtype=np.float32)
    x[np.arange(len(rows))[:,None],rows]=1
    return x[:,:D]

def fit(x,y,k):
    rng=np.random.default_rng(SEED)
    w=(rng.standard_normal((D,H))*np.sqrt(2/D)).astype(np.float32)
    b=np.zeros(H,np.float32)
    v=(rng.standard_normal((H,k))*np.sqrt(2/H)).astype(np.float32)
    c=np.zeros(k,np.float32)
    params=[w,b,v,c]
    m=[np.zeros_like(p) for p in params];q=[np.zeros_like(p) for p in params]
    step=0
    for _ in range(EPOCHS):
        for start in range(0,len(y),BATCH):
            # One permutation per epoch is created below, not per minibatch.
            if start==0: order=rng.permutation(len(y))
            idx=order[start:start+BATCH];a=dense(x[idx]);target=y[idx]
            z=a@w+b;h=np.maximum(z,0);logit=h@v+c
            logit-=logit.max(axis=1,keepdims=True)
            probs=np.exp(logit);probs/=probs.sum(axis=1,keepdims=True)
            probs[np.arange(len(target)),target]-=1
            g=probs/len(target);dh=(g@v.T)*(z>0)
            grads=[a.T@dh,dh.sum(axis=0),h.T@g,g.sum(axis=0)]
            step+=1
            for j,(p,grad) in enumerate(zip(params,grads)):
                m[j]=.9*m[j]+.1*grad;q[j]=.999*q[j]+.001*grad**2
                p-=.003*(m[j]/(1-.9**step))/(np.sqrt(q[j]/(1-.999**step))+1e-8)
    return params

def evaluate(params,x,y):
    w,b,v,c=params;correct=top3=seen=0
    for start in range(0,len(y),BATCH):
        a=dense(x[start:start+BATCH]);gold=y[start:start+BATCH]
        logits=np.maximum(a@w+b,0)@v+c
        ranks=np.argsort(-logits,axis=1,kind="stable")[:,:3]
        correct+=int((ranks[:,0]==gold).sum())
        top3+=int((ranks==gold[:,None]).any(axis=1).sum())
        seen+=int((gold>=0).sum())
    return {"tokens":len(y),"joint_correct":correct,"joint_top3":top3,"gold_labels_seen":seen}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True);args=p.parse_args()
    base="https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-CIRCSE/r2.17/"
    with tempfile.TemporaryDirectory() as d:
        splits={};sources={}
        for split in ("train","dev","test"):
            f=Path(d)/f"{split}.conllu";sources[split]=acquire(base+f"la_circse-ud-{split}.conllu",f);splits[split]=read(f)
        f=Path(d)/"LICENSE.txt";sources["license"]=acquire(base+"LICENSE.txt",f)
    train_hash={sentence_hash(s) for s in splits["train"]};dev_hash={sentence_hash(s) for s in splits["dev"]}
    kept={s:[t for t in splits[s] if sentence_hash(t) not in (train_hash|(dev_hash if s=="test" else set()))] for s in ("dev","test")}
    labels={v:i for i,v in enumerate(sorted({(t[2],t[3]) for s in splits["train"] for t in s if t[2] not in ("_","PUNCT","SYM")}))}
    out={"dataset":"UD Latin CIRCSE r2.17","sources":sources,"config":{"input":D,"hidden":H,"epochs":EPOCHS,"seed":SEED,"batch":BATCH,"learning_rate":.003,"labels":len(labels)},"baseline":{s:eval_model(train(splits["train"]),ss)["counts"] for s,ss in kept.items()},"models":{},"limitations":["Development experiment; official test split already consulted, not blind release gate.","No lexicon candidate constraint, semantic sense ranking or translation assessment.","Hashed-feature MLP, not CNN/GRU; weights not exported; no mobile performance claimed.","Only CIRCSE; dataset-specific label and domain effects. Redistribution and model rights require review."]}
    for ctx in (False,True):
        name="context" if ctx else "word_only";x,y=samples(splits["train"],labels,ctx)
        assert np.all(y>=0)
        t=time.perf_counter();params=fit(x,y,len(labels));elapsed=time.perf_counter()-t
        count=sum(p.size for p in params)
        assert count<=250000
        r={"parameters":int(count),"int8_weight_bytes_estimate":int(count),"training_seconds":elapsed,"evaluation":{}}
        for s,ss in kept.items():
            xx,yy=samples(ss,labels,ctx);r["evaluation"][s]=evaluate(params,xx,yy)
        out["models"][name]=r
        print(json.dumps({"model":name,**r}))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
