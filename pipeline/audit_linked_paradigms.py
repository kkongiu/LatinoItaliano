#!/usr/bin/env python3
"""C02 follow-up: compare canonical degree links without merging identities."""
import argparse,json,sqlite3,tempfile
from pathlib import Path
from collections import Counter
from contextlib import closing
from audit_expansion_paradigms import plan,evaluate_slot,feats_dict,audit
from build_expansion_manifest import build,load_manifest
from consolidate_editorial import PROPOSALS
from import_tei import key
from audit_tei_ocr import metadata

def adjusted_slots(lemma,slots):
    # The explicitly plural consultation entry plures must not be checked as singular.
    if lemma=="plures":
        return [(r,a,{**f,"Number":"Plur"}) for r,a,f in slots]
    return slots

def compare(rows,generate,links):
    by_id={r[0]:r for r in rows}
    cache={}
    def forms(lemma):
        if lemma not in cache:
            cache[lemma]=[(key(f.form),str(f.upos),feats_dict(f.feats)) for f in generate(lemma)]
        return cache[lemma]
    counts=Counter();details=[]
    for link in links:
        if link["relation"] not in ("comparative","superlative"):continue
        row,target=by_id[link["from"]],by_id[link["to"]]
        if row[1]!=link["lemma"] or target[1]!=link["target"] or target[2]!=link["target_pos"]:
            raise ValueError("stale identity link")
        family,slots=plan(*row[1:])
        if family!="adj" or not slots:
            counts["unparsed_degree_links"]+=1;continue
        degree="Cmp" if link["relation"]=="comparative" else "Sup"
        slots=adjusted_slots(row[1],slots)
        counts["parsed_degree_links"]+=1
        for role,alts,expected in slots:
            for alt in alts:
                slot=(role,[alt],{**expected,"Degree":degree})
                direct=evaluate_slot(slot,forms(row[1]),{"ADJ"})[0]
                linked=evaluate_slot(slot,forms(target[1]),{"ADJ"})[0]
                counts["alternatives"]+=1
                counts["direct_degree_feature_match"]+=direct=="feature_match"
                counts["canonical_degree_feature_match"]+=linked=="feature_match"
                counts["union_degree_feature_match"]+=direct=="feature_match" or linked=="feature_match"
                counts["canonical_only"]+=direct!="feature_match" and linked=="feature_match"
                if direct!="feature_match" and linked!="feature_match":
                    details.append({"draft_id":row[0],"lemma":row[1],"role":role,"declared_form":alt})
    return {"counts":dict(counts),"unresolved_draft_slots":details,
        "status":"linked_candidate_diagnostic_only",
        "limitations":["Comparison requires degree as well as case, gender and number; different denominator from C02 baseline.",
        "Canonical target is a pending editorial proposal, not independently validated.",
        "The generator does not distinguish same-key homonyms; no source forms copied and no entry changed."]}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--analyzer",type=Path,required=True);args=p.parse_args()
    from latincy_lexicon.generator import Generator
    gen=Generator.from_json(str(args.analyzer))
    with tempfile.TemporaryDirectory() as d:
        dbpath=Path(d)/"draft.sqlite";build(dbpath,load_manifest())
        with closing(sqlite3.connect(dbpath)) as db:
            rows=db.execute("SELECT d.draft_id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id ORDER BY d.draft_id").fetchall()
        data=json.loads(PROPOSALS.read_text())
        r=compare(rows,lambda lemma:gen.generate(lemma,include_variants=True),data["links"])
        r["analyzer"]=metadata(args.analyzer)
        print(json.dumps(r,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
