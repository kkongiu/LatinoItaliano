#!/usr/bin/env python3
"""C15-C20: local Italian lookup across isolated sources; no merged data release."""
import argparse,json,sqlite3,tempfile
from collections import Counter,defaultdict
from contextlib import closing
from pathlib import Path
from build_editorial_v1 import ROOT
from build_c05_c07 import build_enrichment,DATA
from build_sense_review_packets import tasks,LS_SHA
from build_c08_review import digest
from build_c09_c14 import entries,alternatives,coverage
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_kaikki import acquire,classify
from audit_generated_forms import URL,norm
from benchmark_lookup import WORKS,download_work,tokens,form_index
from benchmark_extended import load_subset
from plan_expansion_1000 import select,GEN_SHA
from stage_lexical_sources import wordnet
from audit_c19_examples import evaluate as evaluate_c19,FILE as C19_FILE
KA_SHA="1f2c6ebea4aa569057a5d2ff53906d74c3d47eeeae10f31021acfa2fff9d713d"
FIXTURE=ROOT/"data/audit/c20-context-probes.json"
def readonly(path):return sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
def stage_italian(path,dbpath,wanted,expected_sha):
    if metadata(path)["sha256"]!=expected_sha:raise ValueError("Kaikki snapshot changed")
    if dbpath.exists():raise FileExistsError(dbpath)
    with closing(sqlite3.connect(dbpath)) as db,db:
        db.executescript("""CREATE TABLE source_snapshot(sha256 TEXT,license TEXT,status TEXT);
        CREATE TABLE lexical_candidate(line INTEGER,ordinal INTEGER,lemma TEXT,search_key TEXT,pos TEXT,glosses TEXT,tags TEXT,
        PRIMARY KEY(line,ordinal));
        CREATE INDEX lookup ON lexical_candidate(search_key);""")
        db.execute("INSERT INTO source_snapshot VALUES(?,'CC-BY-SA-4.0','pending')",(expected_sha,))
        for n,line in enumerate(path.open(encoding="utf-8"),1):
            if not line.strip():continue
            row=json.loads(line)
            if row.get("lang_code")!="la" or not row.get("word"):continue
            k=norm(row["word"])
            if k not in wanted:continue
            for i,s in enumerate(row.get("senses",[])):
                if classify(s)!="gloss_candidate":continue
                g=[x for x in s.get("glosses",[]) if isinstance(x,str) and x.strip()]
                if g:db.execute("INSERT INTO lexical_candidate VALUES(?,?,?,?,?,?,?)",
                    (n,i,row["word"],k,row.get("pos",""),json.dumps(g,ensure_ascii=False),json.dumps(s.get("tags",[]),ensure_ascii=False)))
        assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
def choose(base,ranked,available,targets=(2000,3000,5000)):
    # Only keys with actual Italian lookup content. Never pad with untranslated placeholders.
    extra=[k for k in ranked if k not in base and k in available]
    return {t:set(base)|set(extra[:max(0,t-len(base))]) for t in targets}
def source_keys(ka,wn):
    k={r[0] for r in ka.execute("SELECT DISTINCT search_key FROM lexical_candidate")}
    w={norm(r[0]) for r in wn.execute("SELECT DISTINCT l.normalized_key FROM lat.lemma_synset l JOIN ita.italian_word i USING(synset) WHERE l.phrase='N'")}
    return k,w
def lookup(k,original,ka,wn):
    # Source-labelled records remain distinct, including homonyms and synsets.
    out=[{"source":"original-editorial","id":t["task_id"],"pos":t["pos"],"glosses":[t["gloss"]]} for t in original.get(k,[])]
    for line,ordinal,lemma,pos,g,tags in ka.execute("SELECT line,ordinal,lemma,pos,glosses,tags FROM lexical_candidate WHERE search_key=? ORDER BY line,ordinal",(k,)):
        out.append({"source":"kaikki-it","id":f"line/{line}/senses/{ordinal}","lemma":lemma,"pos":pos,"glosses":json.loads(g),"tags":json.loads(tags)})
    for lemma,pos,synset,word in wn.execute("SELECT DISTINCT l.lemma_original,l.pos,l.synset,i.word FROM lat.lemma_synset l JOIN ita.italian_word i USING(synset) WHERE l.phrase='N' AND l.normalized_key=? ORDER BY 1,2,3,4",(k,)):
        out.append({"source":"latinwordnet+multiwordnet-it","id":synset,"lemma":lemma,"pos":pos,"glosses":[word.replace("_"," ")]})
    return out
def context_probes(probes,original,ka,wn,selected,heads,links):
    counts=Counter();results=[]
    for p in probes:
        k=norm(p["lemma"]);surface=norm(p["surface"])
        candidate=(links.get(surface,set())|({surface} if surface in heads else set()))&selected
        rows=lookup(k,original,ka,wn) if k in selected else []
        expected=set().union(*(alternatives(g) for g in p["acceptable"]))
        supported=[r for r in rows if any(alternatives(g)&expected for g in r["glosses"])]
        counts["cases"]+=1;counts["expected_lemma_retrieved"]+=k in candidate
        counts["expected_lemma_with_italian_candidates"]+=bool(rows)
        counts["acceptable_gloss_overlap_at_given_lemma"]+=bool(supported)
        counts["joint_lemma_and_gloss_retrieval"]+=bool(k in candidate and supported)
        results.append({"id":p["id"],"lemma_retrieved":k in candidate,"gloss_overlap":bool(supported),"candidate_count":len(candidate)})
    pairs=[]
    groups=defaultdict(list)
    for p in probes:groups[(norm(p["lemma"]),norm(p["surface"]))].append(p)
    for (lemma,surface),group in groups.items():
        for i,a in enumerate(group):
            for b in group[i+1:]:
                ea=set().union(*(alternatives(g) for g in a["acceptable"]))
                eb=set().union(*(alternatives(g) for g in b["acceptable"]))
                if ea&eb:continue
                rr={x["id"]:x for x in results}
                pairs.append({"cases":[a["id"],b["id"]],"both_glosses_available":rr[a["id"]]["gloss_overlap"] and rr[b["id"]]["gloss_overlap"],"context_disambiguation_performed":False})
    return {"counts":dict(counts),"cases":results,"contrast_pairs":pairs,"status":"editorial_probe_only_not_independent_gold"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);p.add_argument("--biennio-proxy",action="store_true");p.add_argument("--biennio-priorities",action="store_true");args=p.parse_args()
    if args.biennio_priorities:args.biennio_proxy=True
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);dbpath=folder/"original.sqlite"
        build_enrichment(dbpath,json.loads(DATA.read_text()))
        with closing(readonly(dbpath)) as db:
            ts=tasks(db)
            assert not db.execute("SELECT count(*) FROM sense_source").fetchone()[0]
        original=defaultdict(list)
        for t in ts.values():original[norm(t["search_key"])].append(t)
        base=set(original)
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"forms.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        if metadata(ls)["sha256"]!=LS_SHA or metadata(gen)["sha256"]!=GEN_SHA:raise ValueError("pinned snapshot changed")
        heads={norm(k) for k in entries(ls)}
        train={};holdout={};editions={};corpus={}
        for name,(author,work) in WORKS.items():
            path=folder/(name+".xml");edition,url=download_work(author,work,path)
            ws=[norm(w) for w in tokens(path,400000 if name=="livio" else 200000)]
            corpus[name]=ws
            extra=ws[200000:];ws=ws[:200000];cut=int(len(ws)*0.8)
            train[name]=ws[:cut]+extra;holdout[name]=ws[cut:]
            editions[name]={"edition":edition,"url":url,**metadata(path)}
        probes=json.loads(FIXTURE.read_text())
        wanted={w for ws in list(train.values())+list(holdout.values()) for w in ws}|{norm(x["surface"]) for x in probes}
        if args.biennio_proxy:
            from benchmark_b01 import samples,staged
            proxy,proxy_meta=samples(folder)
            wanted.update(w for ws in proxy.values() for w in ws)
        links=load_subset(gen,wanted,heads)
        for f,ks in form_index(ka).items():
            f=norm(f)
            if f in wanted:links[f].update(norm(k) for k in ks if norm(k) in heads)
        _,scores,authors=select(base,train,heads,links,target=len(base))
        ranked=sorted((k for k in scores if k not in base),key=lambda k:(-scores[k],-len(authors[k]),k))
        priority=set(ranked[:9000])|base
        # Preserve source separation: Kaikki BY-SA, LatinWordNet BY-SA, MultiWordNet BY.
        kp=folder/"kaikki.sqlite";stage_italian(ka,kp,priority,KA_SHA)
        wnreport=wordnet(folder,base)
        with closing(readonly(kp)) as kdb,closing(sqlite3.connect(":memory:")) as wdb:
            wdb.execute("ATTACH DATABASE ? AS lat",((folder/"latinwordnet.sqlite").resolve().as_uri()+"?mode=ro",))
            wdb.execute("ATTACH DATABASE ? AS ita",((folder/"multiwordnet-it.sqlite").resolve().as_uri()+"?mode=ro",))
            wdb.execute("PRAGMA query_only=ON")
            kk,wk=source_keys(kdb,wdb);available=(kk|wk)&priority
            levels=choose(base,ranked[:9000],available)
            report_levels={}
            for target,selected in levels.items():
                additions=selected-base
                counts=Counter();pos_keys=set()
                for k in sorted(additions):
                    rows=lookup(k,{},kdb,wdb)
                    if not rows:raise ValueError("empty Italian lookup")
                    counts.update(r["source"] for r in rows)
                    if any(r.get("pos") for r in rows):pos_keys.add(k)
                report_levels[str(target)]={"keys":len(selected),"target_met":len(selected)==target,
                   "original_keys":len(base),"additional_source_backed_keys":len(additions),
                   "kaikki_keys":len(additions&kk),"wordnet_keys":len(additions&wk),"both":len(additions&kk&wk),
                   "source_records":dict(counts),"additional_keys_with_source_pos":len(pos_keys),
                   "inventory_sha256":digest(sorted(selected)),
                   "holdout":{a:coverage(ws,selected,heads,links) for a,ws in holdout.items()}}
            selected=levels[5000]
            semantic=context_probes(probes,original,kdb,wdb,selected,heads,links)
            enrichment=evaluate_c19(json.loads(C19_FILE.read_text()),ts,corpus,json.loads(DATA.read_text()))
            gram={"original_governance_frames":80,"additional_original_syntax_proposals":enrichment["new_syntax_proposals"],"new_keys_with_source_pos":report_levels["5000"]["additional_keys_with_source_pos"],
                "source_tags_preserved":True,"new_verified_paradigms":0,"new_verified_governance":0}
            report={"levels":report_levels,"C18":gram,"C19":enrichment,"C20":semantic,"priority_keys":len(priority),
              "priority_additional_keys_with_italian":len(available-base),"original_senses":len(ts),"new_original_senses":0,
              "verified_senses":0,"editions":editions,"source_sha256":{"ls":LS_SHA,"kaikki":KA_SHA,"generated":GEN_SHA},
              "limitations":["External source records are not original editorial definitions; WordNet words are synset candidates, not verified translations.",
                "No persistent mixed-source index, no raw data exported, rights remain pending.",
                "Source POS labels are not verified paradigms or reggenze. Context probes are editorial, exact overlap at supplied lemma, not translation accuracy."]}
        if args.biennio_proxy:
            report["biennio_proxy"]={"status":"classical_proxy_not_school_gold","source_snapshots":proxy_meta,
                "inventory_sha256":digest(sorted(selected)),"staged_5000":staged(proxy,selected,heads,links)}
        if args.biennio_priorities:
            from diagnose_b04 import diagnose
            report["biennio_priorities"]=diagnose(folder,proxy,selected,heads,links,available)
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
