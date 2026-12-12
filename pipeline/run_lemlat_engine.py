#!/usr/bin/env python3
"""Run pinned upstream LEMLAT standalone on a temporary, noncommercial CI runner.
Not shipped with app. No XML, corpus, or source database exported.
"""
import argparse,hashlib,json,os,re,subprocess,tarfile,tempfile,time
from collections import Counter,defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET
from audit_tei_ocr import fetch,metadata,SOURCES
from audit_generated_forms import URL,norm
from audit_kaikki import acquire
from benchmark_lookup import form_index
from benchmark_extended import load_subset
from extract_calonghi import headwords
from compare_lemlat_morphology import read_gold,evaluate,codebook,decode
from stage_lexical_sources import lemlat
import sqlite3

REV="e8328948fb4b9b73b625aeda3639137c5e49a1ff"
ARCHIVE=f"https://raw.githubusercontent.com/CIRCSE/LEMLAT3/{REV}/bin/linux_embedded_64.tar.gz"
BLOB="f3a4324e0ffee46c9d60d6a7bad77c17cfd7fdd2"
CONTROL="amo amamus amaverunt rosa rosae puellarum tulit fero sunt est vis petunt petivit virtutis iure ius profectus proficiscitur consulibus domi domum".split()

def install(folder):
    archive=folder/"engine.tar.gz"
    fetch(ARCHIVE,archive)
    with archive.open("rb") as f:
        h=hashlib.sha1(f"blob {archive.stat().st_size}\0".encode())
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    if h.hexdigest()!=BLOB:raise ValueError("archive blob mismatch")
    target=folder/"engine";target.mkdir()
    with tarfile.open(archive) as tf:tf.extractall(target,filter="data")
    found=[p for p in target.rglob("lemlat") if p.is_file() and os.access(p,os.X_OK)]
    if len(found)!=1:raise ValueError("standalone executable not uniquely found")
    return found[0],metadata(archive)

def read_output(path,requested):
    root=ET.parse(path).getroot()
    if root.tag!="LEMLAT":raise ValueError("unexpected XML root")
    links=defaultdict(set);c=Counter();codes=Counter();raw_features=Counter()
    for block in root.findall("Analyses"):
        form=norm(block.findtext("input_worform") or "")
        if form not in requested:raise ValueError("unexpected form in XML")
        c["analyzed_blocks"]+=1
        for a in block.findall("Analysis"):
            c["analysis_nodes"]+=1
            for node in a.findall("./morphological_analyses/morphological_feats"):
                s=(node.text or "").strip()
                codes[str(len(s))]+=1
                raw_features[s]+=1
            for l in a.findall("./Lemmas/Lemma"):
                # Hyperlemma, untyped primary and explicit hypo/intermediate alternatives kept distinct.
                lemma=l.get("lemma") or ""
                if lemma:
                    links[form].add(norm(lemma))
                    c["lemma_nodes"]+=1
                    if l.get("n_id"):c["lemma_nodes_with_source_id"]+=1
                    if l.get("type"):c["typed_lemma_nodes"]+=1
    return links,dict(c),dict(codes),raw_features

class EngineMemoryCrash(RuntimeError):
    pass

def run_engine(exe,words,name):
    # Short relative filenames: upstream command line buffers have fixed size.
    inp=exe.parent/(name+".txt");out=exe.parent/(name+".xml")
    out.unlink(missing_ok=True)
    inp.write_text("\n".join(sorted(words))+"\n",encoding="ascii")
    t=time.perf_counter()
    env={k:v for k,v in os.environ.items() if k in {"PATH","LANG","LC_ALL","HOME","TMPDIR"}}
    library_dirs=sorted({str(p.parent) for p in exe.parent.rglob("*.so*") if p.is_file()}|{str(exe.parent)})
    env["LD_LIBRARY_PATH"]=os.pathsep.join(library_dirs)
    env["HOME"]=str(exe.parent)
    p=subprocess.run([str(exe),"-s","3","-i",inp.name,"-x",out.name],cwd=exe.parent,
        env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
    elapsed=time.perf_counter()-t
    if p.returncode in {-6,-11}:
        raise EngineMemoryCrash("upstream process aborted or segfaulted")
    if p.returncode or not out.is_file():
        # No raw analysis content in logs. Only runtime diagnostic.
        print(json.dumps({"engine_returncode":p.returncode,"output_file_exists":out.is_file(),
           "diagnostic":p.stdout.decode("utf-8","replace")[-1800:]}))
        raise RuntimeError("standalone execution failed")
    links,codes_count,widths,features=read_output(out,words)
    return links,{"seconds":round(elapsed,3),"requested_types":len(words),"recognized_types":len(links),
         "xml_bytes":out.stat().st_size,"counts":codes_count,"feature_code_widths":widths},features

def run_isolated(exe,words,runner=run_engine,chunk_size=128,max_calls=512):
    """Retry only memory-failed batches; never trust a partial XML result."""
    links=defaultdict(set);counts=Counter();widths=Counter();features=Counter()
    failed=set(); calls=0; crashes=0; xml_bytes=0
    def visit(batch):
        nonlocal calls,crashes,xml_bytes
        if calls>=max_calls:raise RuntimeError("batch recovery call budget exceeded")
        calls+=1
        try:
            got,stats,feat=runner(exe,set(batch),"batch")
        except EngineMemoryCrash:
            crashes+=1
            if len(batch)==1:failed.add(batch[0]);return
            mid=len(batch)//2
            visit(batch[:mid]);visit(batch[mid:]);return
        for k,v in got.items():links[k].update(v)
        counts.update(stats["counts"]);widths.update(stats["feature_code_widths"])
        features.update(feat);xml_bytes+=stats["xml_bytes"]
    start=time.perf_counter()
    ordered=sorted(words)
    for i in range(0,len(ordered),chunk_size):visit(ordered[i:i+chunk_size])
    if not links:raise ValueError("engine returned no analyses")
    return links,{"seconds":round(time.perf_counter()-start,3),"requested_types":len(words),
      "recognized_types":len(links),"memory_failed_types":len(failed),
      "engine_calls":calls,"memory_crashes":crashes,"xml_bytes_successful_batches":xml_bytes,
      "counts":dict(counts),"feature_code_widths":dict(widths)},features,failed

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--max-types",type=int,default=3000);p.add_argument("--smoke-only",action="store_true");p.add_argument("--compare-policies",action="store_true");p.add_argument("--compare-adapters",action="store_true");p.add_argument("--corpus-set",choices=("development","udante"),default="development");args=p.parse_args()
    if args.compare_adapters and not args.compare_policies:p.error("--compare-adapters requires --compare-policies")
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);exe,archive=install(folder)
        controls=set(map(norm,CONTROL))
        smoke,sm,feats=run_engine(exe,controls,"smoke")
        expected={"amamus":"amo","amaverunt":"amo","puellarum":"puella","tulit":"fero","sunt":"sum","consulibus":"consul","virtutis":"uirtus"}
        sm["expected_lemma_checks"]={f:norm(l) in smoke.get(norm(f),set()) for f,l in expected.items()}
        print(json.dumps({"archive":archive,"smoke":sm},ensure_ascii=False),flush=True)
        if args.smoke_only:return
        from morphology_eval_partitions import plan,split
        gold={};sources={};development={}
        for tb,short in [("CIRCSE","circse"),("PROIEL","proiel"),("Perseus","perseus")]:
            url=f"https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-{tb}/r2.17/la_{short}-ud-test.conllu"
            path=folder/(short+".conllu");fetch(url,path)
            development[tb]=read_gold(path);sources[tb]=metadata(path)
        dev_types={f for rows in development.values() for f,_,_ in rows}
        if args.corpus_set=="udante":
            url="https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-UDante/r2.17/la_udante-ud-test.conllu"
            path=folder/"udante.conllu";fetch(url,path)
            gold={"UDante":read_gold(path)};sources["UDante"]=metadata(path)
        else:gold=development
        freq,frequent,wanted,evaluated=plan(gold,args.max_types)
        engine,stats,features,failed=run_isolated(exe,wanted,max_calls=max(512,2*len(wanted)+1))
        # Decode feature widths against original source codebook. Do not equate to UD labels.
        lemlat(folder,set())
        with sqlite3.connect(folder/"lemlat.sqlite") as db:book=codebook(db)
        stats["feature_nodes_decodable"]=sum(n for s,n in features.items() if decode(s,book) is not None)
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"generated.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        assert metadata(ls)["sha256"]=="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
        assert metadata(gen)["sha256"]=="98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc"
        heads={norm(h) for h in headwords(ls)}
        genindex=load_subset(gen,evaluated,heads);kaindex=defaultdict(set)
        for f,ks in form_index(ka).items():
            f=norm(f)
            if f in evaluated:kaindex[f].update(norm(k) for k in ks)
        report={"corpus_set":args.corpus_set,"full_evaluation":args.max_types==0,"distinct_evaluated_forms":len(evaluated),"engine_unsupported_forms":len(evaluated-wanted),"engine":stats,"source_snapshots":{"ls":metadata(ls),"kaikki":metadata(ka),"generated":metadata(gen),"ud":sources},
          "evaluation":{tb:{"full_tokens":len(rows),"memory_failed_tokens":sum(r[0] in failed for r in rows),"selected":evaluate([r for r in rows if r[0] in evaluated],{"kaikki":kaindex,"generated":genindex,"lemlat":engine},heads)["counts"]} for tb,rows in gold.items()},
          "limitations":"Full evaluation includes non-ASCII and unsupported types when max-types=0. UDante is an additional medieval-literary corpus; not proven independent of dictionary sources. Previously inspected development UD test; exact normalized lemma recall only; no context ranking or feature gold mapping. Failed types remain in denominator and contribute no LEMLAT candidates. Batch isolation is a diagnostic workaround, not a memory safety fix. Engine upstream Linux not tablet. NC-SA isolated and no source payload released."}
        if args.compare_policies:
            from run_whitaker_comparison import install as install_whitaker, analyze
            from compare_morphology_policies import compare,aggregate
            parser,finder,source=install_whitaker(folder)
            wi,wstats=analyze(parser,finder,wanted)
            comparisons={tb:compare([r for r in rows if r[0] in evaluated],heads,kaindex,genindex,wi,engine,failed)
              for tb,rows in gold.items()}
            partitions={}
            for tb,rows in gold.items():
                for label,subset in split([r for r in rows if r[0] in evaluated],frequent,dev_types).items():
                    partitions.setdefault(label,{})[tb]=compare(subset,heads,kaindex,genindex,wi,engine,failed)
            report["policy_comparison"]={"aggregate":aggregate(comparisons),
                "partitions":{k:aggregate(v) for k,v in partitions.items()},
                "per_corpus":{k:{a:b for a,b in v.items() if a!="by_pos"} for k,v in comparisons.items()},
                "whitaker":wstats,"whitaker_source":source}
            if args.compare_adapters:
                from whitaker_adapter import analyze_versions
                versions,_,adapter_stats=analyze_versions(parser,finder,wanted)
                if any(versions["v1"].get(f,set())!=wi.get(f,set()) for f in wanted):
                    raise ValueError("adapter v1 differs from published baseline")
                versions_report={}
                for v,index in versions.items():
                    result={tb:compare([r for r in rows if r[0] in evaluated],heads,kaindex,genindex,index,engine,failed)
                        for tb,rows in gold.items()}
                    versions_report[v]={"aggregate":aggregate(result),
                        "per_corpus":{k:{"policies":x["policies"],"by_pos":x["by_pos"]} for k,x in result.items()}}
                report["adapter_policy_comparison"]={"stats":adapter_stats,"versions":versions_report}
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
