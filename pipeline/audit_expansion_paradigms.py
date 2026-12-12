#!/usr/bin/env python3
"""C02: compare declared principal parts with a pinned generator, no automatic correction."""
import argparse,json,re,sqlite3,tempfile,importlib.metadata
from collections import Counter,defaultdict
from contextlib import closing
from pathlib import Path
from build_expansion_manifest import build,load_manifest
from audit_tei_ocr import metadata
from import_tei import key

WORD=re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ]+$")
def simple_slot(text,role,feat):
    alts=[x.strip() for x in text.split("/")]
    if not alts or any(not WORD.fullmatch(x) for x in alts):return None
    return (role,alts,feat)
def plan(lemma,pos,paradigm):
    # Explicitly conservative: punctuation or qualifiers in a slot make it unparsed.
    p=pos.lower()
    if "/" in p or " e avverbio" in p or " e congiunzione" in p:return "mixed",[]
    parts=[s.strip() for s in paradigm.split(",")]
    family="verb" if p.startswith("verbo") else "noun" if p.startswith("sostantivo") else "adj" if p.startswith("aggettivo") and "numerale" not in p and "pronome" not in p else "other"
    if family=="other":return family,[]
    if family=="verb":
        if len(parts) not in (4,5) or "impersonale" in p or key(parts[0])!=key(lemma):return family,[]
        raw=[(parts[0],"present_1sg",{"VerbForm":"Fin","Mood":"Ind","Tense":"Pres","Person":"1","Number":"Sing"}),
             (parts[1],"present_2sg",{"VerbForm":"Fin","Mood":"Ind","Tense":"Pres","Person":"2","Number":"Sing"}),
             (parts[2],"perfect_1sg",{"VerbForm":"Fin","Mood":"Ind","Tense":"Past","Aspect":"Perf","Person":"1","Number":"Sing"}),
             (parts[-1],"present_infinitive",{"VerbForm":"Inf","Tense":"Pres"})]
        if len(parts)==5:raw.insert(3,(parts[3],"supine",{"VerbForm":"Sup","Case":"Acc"}))
        # Check only the participial component of an expressly declared compound perfect.
        # This is not a check of the whole finite verb form.
        compound=re.fullmatch(r"([A-Za-z]+) sum",parts[2])
        if compound:
            raw[2]=(compound.group(1),"perfect_participle_component",{"VerbForm":"Part","Tense":"Past","Case":"Nom","Number":"Sing","Gender":"Masc"})
    elif family=="noun":
        if len(parts)!=2 or key(parts[0])!=key(lemma):return family,[]
        # Gender and plural labels are editorial metadata, not surface characters.
        gen=re.sub(r"\s*\((?:m\.|f\.|n\.|m\./f\.|n\. pl\.)\)$","",parts[1]).strip()
        plural="plurale" in p or "pl." in parts[1]
        number="Plur" if plural else "Sing"
        raw=[(parts[0],"nominative",{"Case":"Nom","Number":number}),(gen,"genitive",{"Case":"Gen","Number":number})]
    else:
        if key(parts[0])!=key(lemma):return family,[]
        if len(parts)==2:
            second=parts[1]
            # Heuristic for one-termination adjectives with explicit genitive,
            # and two-termination -is/-e forms. Do not guess other layouts.
            if WORD.fullmatch(second) and second.endswith("is"):
                raw=[(parts[0],"adj_nom_common",{"Case":"Nom","Number":"Sing"}),
                     (second,"adj_genitive",{"Case":"Gen","Number":"Sing"})]
            elif WORD.fullmatch(second) and parts[0].endswith("is") and second.endswith("e"):
                raw=[(parts[0],"adj_nom_common",{"Case":"Nom","Number":"Sing"}),
                     (second,"nom_n",{"Case":"Nom","Number":"Sing","Gender":"Neut"})]
            else:return family,[]
            return family,[s for t,r,f in raw if (s:=simple_slot(t,r,f)) is not None]
        if len(parts)!=3:return family,[]
        third=re.sub(r"\s*\(gen\.\s+[A-Za-z]+\)$","",parts[2]).strip()
        raw=[(parts[0],"nom_m",{"Case":"Nom","Number":"Sing","Gender":"Masc"}),
            (parts[1],"nom_f",{"Case":"Nom","Number":"Sing","Gender":"Fem"}),
            (third,"nom_n",{"Case":"Nom","Number":"Sing","Gender":"Neut"})]
    slots=[simple_slot(t,r,f) for t,r,f in raw]
    return family,[s for s in slots if s is not None]

def feats_dict(value):
    if isinstance(value,dict):return {str(k):str(v) for k,v in value.items()}
    if isinstance(value,str):
        return dict(x.split("=",1) for x in value.split("|") if "=" in x)
    return {}
def matches(actual,expected):
    return all(v in actual.get(k,"").split(",") for k,v in expected.items())
def evaluate_slot(slot,forms,allowed_pos):
    role,alts,expected=slot
    per=[]
    for a in alts:
        surface=key(a)
        exact=[f for f in forms if f[0]==surface]
        typed=[f for f in exact if f[1] in allowed_pos]
        feature=[f for f in typed if matches(f[2],expected)]
        per.append("feature_match" if feature else "pos_surface_only" if typed else "other_pos_surface_only" if exact else "not_generated")
    # Keep every declared alternative: one matched variant never hides another missing variant.
    return per
def audit(rows,generate):
    counts=Counter();roles=defaultdict(Counter);families=defaultdict(Counter);flags=[]
    multiplicity=Counter(key(r[1]) for r in rows);cache={}
    for ident,lemma,pos,paradigm in rows:
        counts["identities"]+=1
        family,slots=plan(lemma,pos,paradigm);c=families[family];c["identities"]+=1
        if not slots:c["unparsed"]+=1;counts["unparsed"]+=1;continue
        counts["parsed"]+=1;c["parsed"]+=1
        k=key(lemma)
        if k not in cache:
            cache[k]=[(key(f.form),str(f.upos),feats_dict(f.feats)) for f in generate(lemma)]
        forms=cache[k]
        if forms:counts["identities_with_generated_candidates"]+=1
        else:counts["identities_without_generated_candidates"]+=1
        ambiguous=multiplicity[k]>1
        if ambiguous:counts["parsed_homonym_identities"]+=1
        allowed={"verb":{"VERB","AUX"},"noun":{"NOUN","PROPN"},"adj":{"ADJ"}}[family]
        outcomes=[]
        for slot in slots:
            values=evaluate_slot(slot,forms,allowed)
            for alt,state in zip(slot[1],values):
                for counter in (counts,c,roles[slot[0]]):
                    counter["declared_alternatives"]+=1;counter[state]+=1
                outcomes.append((slot[0],alt,state))
        if all(o[2]=="feature_match" for o in outcomes):counts["all_parsed_slots_feature_match"]+=1
        if not ambiguous and any(o[2]!="feature_match" for o in outcomes):
            # Only original draft form and diagnostic category; no upstream lexical payload.
            flags.append({"draft_id":ident,"lemma":lemma,"pos":pos,"flags":[{"role":r,"declared_form":a,"state":s} for r,a,s in outcomes if s!="feature_match"]})
    return {"counts":dict(counts),"by_family":{k:dict(v) for k,v in families.items()},"by_role":{k:dict(v) for k,v in roles.items()},
        "nonhomonym_review_candidates":len(flags),"flags":flags,
        "status":"candidate_comparison_only","limitations":["Unparsed slots and identities are not validated; a generated form can be wrong or incomplete.",
        "Same-key homonyms are not resolved by the generator; all their apparent matches remain ambiguous.",
        "Perfect tense/aspect and supine checks use explicit UD-like features; upstream convention differences can cause mismatches.",
        "No automatic corrections, no source output redistributed."]}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--analyzer",type=Path,required=True);p.add_argument("--emit-draft-flags",action="store_true");args=p.parse_args()
    from latincy_lexicon.generator import Generator
    gen=Generator.from_json(str(args.analyzer))
    with tempfile.TemporaryDirectory() as d:
        dbpath=Path(d)/"draft.sqlite";build(dbpath,load_manifest())
        with closing(sqlite3.connect(dbpath)) as db:
            rows=db.execute("SELECT d.draft_id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id ORDER BY d.draft_id").fetchall()
        report=audit(rows,lambda lemma:gen.generate(lemma,include_variants=True))
        report["package_version"]=importlib.metadata.version("latincy-lexicon");report["analyzer"]=metadata(args.analyzer)
        # Keep detailed draft-only flags local in the temporary directory.
        (Path(d)/"paradigm-triage.json").write_text(json.dumps(report,ensure_ascii=False))
        if not args.emit_draft_flags:report.pop("flags")
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
