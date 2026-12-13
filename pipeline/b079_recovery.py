#!/usr/bin/env python3
"""Second-pass candidate recovery; never overwrite or certify B074 drafts."""
import argparse,hashlib,json,sqlite3,time,re,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from audit_tei_ocr import tag
from b074_translation import senses

SKIP={"cit","quote","bibl","ref","sense","orth","gramGrp","etym","note","foreign","usg"}
def plain(node):
    out=[node.text or ""]
    for child in node:
        if tag(child) not in SKIP:
            out.append(plain(child))
        # A citation tail may introduce another definition: do not infer its role.
        if tag(child) not in {"cit","quote","bibl","sense"}:
            out.append(child.tail or "")
    return " ".join(" ".join(out).split()).strip(" ,;:.")

def walk(node,path=()):
    for i,c in enumerate(node):
        p=path+(f"{tag(c)}[{i}]",)
        if tag(c)=="sense":
            yield "/".join(p),c
        yield from walk(c,p)

def acceptable(s):
    # Conservative structural filter, not an English-language classifier.
    return len(s)>=4 and len(s)<=600 and len(re.findall(r"[A-Za-z]+",s))>=2

def self_test():
    e=ET.fromstring('<entry><sense>to run <cit><quote>LATIN</quote></cit><sense>to walk</sense></sense></entry>')
    assert plain(e[0])=="to run"
    assert len(list(walk(e)))==2

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("ls","drafts","output","report","model"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--shard",type=int,required=True)
    p.add_argument("--shards",type=int,default=16)
    a=p.parse_args()
    if not 0<=a.shard<a.shards: raise ValueError("Invalid shard")
    self_test()
    from transformers import MarianMTModel,MarianTokenizer
    import torch
    torch.set_num_threads(2)
    start=time.monotonic()
    work={}
    counts=Counter()
    def assign(sid,loc,s,kind,old=None,h=None):
        h=h or hashlib.sha256(s.encode()).hexdigest()
        if int(h[:16],16)%a.shards!=a.shard:return
        work.setdefault((h,kind,s,old),set()).add((sid,loc))
    with sqlite3.connect(a.ls) as db:
        db.execute("ATTACH DATABASE ? AS tr",(str(a.drafts),))
        mapping={loc:sid for sid,loc in db.execute("SELECT sense_id,locator FROM sense_source")}
        covered={x[0] for x in db.execute("SELECT DISTINCT sense_id FROM tr.association")}
        flagged={(sid,h):(t,flags) for sid,h,t,flags in db.execute("""SELECT DISTINCT a.sense_id,d.source_sha256,d.italian,d.flags FROM tr.association a JOIN tr.draft d USING(source_sha256) WHERE d.flags<>''""")}
        for eid,xml,loc in db.execute("SELECT r.entry_id,r.source_xml,e.locator FROM tei_entry_raw r JOIN entry_source e ON e.entry_id=r.entry_id"):
            root=ET.fromstring(xml)
            for path,glosses in senses(root):
                full=loc+"/"+path
                sid=mapping[full]
                for s in glosses:
                    h=hashlib.sha256(s.encode()).hexdigest()
                    if (sid,h) in flagged:assign(sid,full,s,"REDECODE",flagged[(sid,h)][0],h)
            for path,node in walk(root):
                full=loc+"/"+path
                sid=mapping[full]
                if sid in covered:continue
                s=plain(node)
                if acceptable(s):assign(sid,full,s,"RECOVER")
    tok=MarianTokenizer.from_pretrained(a.model,local_files_only=True)
    model=MarianMTModel.from_pretrained(a.model,local_files_only=True,use_safetensors=False).eval()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    ordered=sorted(work,key=lambda x:(len(x[2]),x[0]))
    with a.output.open("w",encoding="utf-8") as f:
        for i in range(0,len(ordered),16):
            batch=[]
            for row in ordered[i:i+16]:
                if len(tok(row[2]).input_ids)>512:
                    counts["too_long"]+=1
                else:batch.append(row)
            if not batch:continue
            inputs=tok([x[2] for x in batch],return_tensors="pt",padding=True)
            with torch.inference_mode():
                pred=model.generate(**inputs,num_beams=4,max_new_tokens=192)
            for row,t in zip(batch,tok.batch_decode(pred,skip_special_tokens=True)):
                h,kind,s,old=row
                t=t.strip()
                if not t:
                    counts["empty"]+=1;continue
                flags=[]
                if t.casefold()==s.casefold():flags.append("UNCHANGED")
                if len(t)>max(40,4*len(s)):flags.append("LENGTH_OUTLIER")
                if kind=="RECOVER":flags.append("UNMARKED_SOURCE")
                if old==t:flags.append("SAME_AS_FIRST_PASS")
                counts[kind]+=1
                counts["linked_"+kind]+=len(work[row])
                counts["formal_flag_free"]+=not any(x in flags for x in ("UNCHANGED","LENGTH_OUTLIER"))
                f.write(json.dumps({"hash":h,"kind":kind,"italian":t,"flags":flags,"associations":sorted(work[row]),"status":"MACHINE_CANDIDATE"},ensure_ascii=False)+"\n")
    report={"shard":a.shard,"assigned_unique":len(work),"counts":dict(counts),"seconds":round(time.monotonic()-start,2),"verified":0,
    "limitations":["Four-beam decoding is a second pass of the same model, not independent linguistic validation.","Unmarked text is a recovery candidate, not confirmed English gloss.","No prior draft replaced."]}
    a.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
