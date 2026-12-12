#!/usr/bin/env python3
"""B04.3–5: nested, school-prioritized source-backed candidate inventories.
No source payload, merged index, or inferred independent approval is exported.
"""
import argparse,json,sqlite3,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing
from build_editorial_v1 import ROOT
from build_b062 import build
from benchmark_b01 import samples,index,measure
from build_b041_b042 import segmented_index
from build_c15_c20 import stage_italian,source_keys,readonly,KA_SHA
from build_sense_review_packets import LS_SHA
from build_c09_c14 import entries
from plan_expansion_1000 import select,GEN_SHA
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_kaikki import acquire
from benchmark_lookup import WORKS,download_work,tokens,form_index
from benchmark_extended import load_subset
from audit_generated_forms import URL,norm
from stage_lexical_sources import wordnet
from build_c08_review import digest
DEV2=ROOT/"data/audit/b02-new-proxy.json"
DEV3=ROOT/"data/audit/b043-new-proxy.json"
TEST=ROOT/"data/audit/b061-new-proxy.json"
TARGETS=(2000,3000,5000)
def levels(base,available,school_scores,classic_scores,authors):
    # Rank by school-development relevance first, then classical corpus support.
    # No test data enters scores, selection or ranking.
    rank=sorted(available-base,key=lambda k:(-school_scores.get(k,0),-classic_scores.get(k,0),-len(authors.get(k,())),k))
    return {n:base|set(rank[:max(0,n-len(base))]) for n in TARGETS}
def evaluate(groups,direct,forms,selected,heads,links):
    # Different units: original entry identities vs external candidate normalized keys.
    # Deduplicate within each layer, count token coverage once; do not infer identity equivalence.
    local=set(direct)|set(forms);seg=segmented_index(groups,direct,forms)
    totals=Counter();windows={};missing=Counter()
    for name,words in groups.items():
        c=Counter()
        for w in words:
            external=(links.get(w,set())|({w} if w in heads else set()))&selected
            c["tokens"]+=1
            if w in local:c["original_exact"]+=1
            elif external:c["additional_external_candidate"]+=1
            elif w in seg:c["additional_segmentation_candidate"]+=1
            else:missing[w]+=1
            if len(external)>1:c["multiple_external_keys"]+=1
        totals.update(c)
        windows[name]=dict(c)
    n=totals["tokens"];exact=totals["original_exact"]+totals["additional_external_candidate"];with_seg=exact+totals["additional_segmentation_candidate"]
    return {"counts":dict(totals),"exact_union_pct":round(100*exact/n,2),"with_segmentation_pct":round(100*with_seg/n,2),
        "windows":windows,"remaining_to_90pct_exact":max(0,(90*n+99)//100-exact),"remaining_to_95pct_exact":max(0,(95*n+99)//100-exact),
        "missing_surface_count":len(missing),"missing_top20":missing.most_common(20)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);dbpath=folder/"original.sqlite";original=build(dbpath)
        with closing(readonly(dbpath)) as db:
            direct,forms=index(db)
            assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
        base=set(direct)
        dev,devmeta=samples(folder)
        dev2,dev2meta=samples(folder,DEV2)
        dev3,dev3meta=samples(folder,DEV3)
        test,testmeta=samples(folder,TEST)
        school={**dev,**dev2,**dev3}
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"forms.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        assert metadata(ls)["sha256"]==LS_SHA and metadata(gen)["sha256"]==GEN_SHA and metadata(ka)["sha256"]==KA_SHA
        heads={norm(k) for k in entries(ls)}
        classic={};edition_meta={}
        for name,(author,work) in WORKS.items():
            path=folder/(name+".xml");edition,url=download_work(author,work,path)
            ws=[norm(w) for w in tokens(path,400000 if name=="livio" else 200000)]
            extra=ws[200000:];first=ws[:200000];cut=int(len(first)*.8)
            classic[name]=first[:cut]+extra
            edition_meta[name]={"edition":edition,"url":url,**metadata(path)}
        wanted={w for ws in list(classic.values())+list(school.values())+list(test.values()) for w in ws}
        links=load_subset(gen,wanted,heads)
        for f,ks in form_index(ka).items():
            f=norm(f)
            if f in wanted:links[f].update(norm(k) for k in ks if norm(k) in heads)
        _,school_scores,school_authors=select(base,school,heads,links,target=len(base))
        _,classic_scores,classic_authors=select(base,classic,heads,links,target=len(base))
        # All train-supported candidates, not restricted to the old C20 9000 keys.
        pool=set(school_scores)|set(classic_scores)|base
        kp=folder/"kaikki.sqlite";stage_italian(ka,kp,pool,KA_SHA)
        wordnet(folder,base)
        with closing(readonly(kp)) as kdb,closing(sqlite3.connect(":memory:")) as wdb:
            wdb.execute("ATTACH DATABASE ? AS lat",((folder/"latinwordnet.sqlite").resolve().as_uri()+"?mode=ro",))
            wdb.execute("ATTACH DATABASE ? AS ita",((folder/"multiwordnet-it.sqlite").resolve().as_uri()+"?mode=ro",))
            wdb.execute("PRAGMA query_only=ON")
            kk,wk=source_keys(kdb,wdb);available=(kk|wk)&pool
            result={}
            previous=base
            for n,selected in levels(base,available,school_scores,classic_scores,classic_authors).items():
                assert previous<=selected and selected-base<=available
                added=selected-base
                result[str(n)]={"keys":len(selected),"target_met":len(selected)==n,"original_draft_keys":len(base),
                    "additional_source_backed_keys":len(added),"kaikki_keys":len(added&kk),"wordnet_keys":len(added&wk),
                    "both_sources":len(added&kk&wk),"new_since_previous":len(selected-previous),
                    "inventory_sha256":digest(sorted(selected)),
                    "B01_development":evaluate(dev,direct,forms,selected,heads,links),
                    "B02_development":evaluate(dev2,direct,forms,selected,heads,links),
                    "B043_development":evaluate(dev3,direct,forms,selected,heads,links),
                    "new_work_proxy":evaluate(test,direct,forms,selected,heads,links),
                    "independently_reviewed_additions":0}
                previous=selected
        report={"original":original,"available_source_keys_in_train_pool":len(available-base),"levels":result,
          "local_only":{"B01":measure(dev,direct,forms),"B02":measure(dev2,direct,forms),"new_work_proxy":measure(test,direct,forms)},
          "source_sha256":{"ls":LS_SHA,"kaikki":KA_SHA,"generated":GEN_SHA},"editions":edition_meta,
          "proxy_snapshots":{"B01":devmeta,"B02":dev2meta,"B043":dev3meta,"new":testmeta},
          "status":"source_isolated_candidates_only","limitations":["Original keys are drafts, not independently reviewed.","Additional keys have source-backed Italian candidates, not original definitions or approved translations.","Only aggregate statistics, no external payload or mixed index persisted.","New works not actual assigned school versions or semantic gold; same author Nepos, possible earlier editorial exposure.","Candidate retrieval is not contextual correctness; segmentation separate."]}
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
