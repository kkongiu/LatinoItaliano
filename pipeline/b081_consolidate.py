#!/usr/bin/env python3
"""B081/B082: reconcile all candidate evidence in an isolated database."""
import argparse,json,sqlite3,re,time
from pathlib import Path
from collections import Counter

def main():
    p=argparse.ArgumentParser()
    for n in ("db","ls","drafts","morphology","recovery","report"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    counts=Counter()
    with sqlite3.connect(a.db) as db:
        db.execute("PRAGMA foreign_keys=ON")
        for alias,path in (("ls",a.ls),("tr",a.drafts),("m",a.morphology)):
            db.execute("ATTACH DATABASE ? AS "+alias,(path.resolve().as_uri()+"?mode=ro",))
        scalar=lambda q:db.execute(q).fetchone()[0]
        doc=scalar("SELECT id FROM source_document WHERE source_key='perseus-ls'")
        locator=dict(db.execute("SELECT locator,sense_id FROM sense_source WHERE document_id=?",(doc,)))
        source=dict(db.execute("SELECT id,locator FROM ls.sense JOIN ls.sense_source ON sense.id=sense_source.sense_id"))
        covered={r[0] for r in db.execute("SELECT DISTINCT sense_id FROM tr.association")}
        old={(sid,h) for sid,h in db.execute("SELECT DISTINCT a.sense_id,d.source_sha256 FROM tr.association a JOIN tr.draft d USING(source_sha256) WHERE d.flags<>''")}
        db.executescript("""
        CREATE TABLE recovery_candidate(hash TEXT NOT NULL,kind TEXT NOT NULL,italian TEXT NOT NULL,flags TEXT NOT NULL,PRIMARY KEY(hash,kind));
        CREATE TABLE recovery_association(hash TEXT NOT NULL,kind TEXT NOT NULL,sense_id INTEGER NOT NULL REFERENCES sense(id),source_sense_id INTEGER NOT NULL,locator TEXT NOT NULL,PRIMARY KEY(hash,kind,sense_id),FOREIGN KEY(hash,kind) REFERENCES recovery_candidate(hash,kind));
        CREATE INDEX recovery_sense ON recovery_association(sense_id);
        """)
        seen=set();recovered=set();redecoded=set()
        for folder in sorted(a.recovery.glob("b079-recovery-*")):
            report=json.loads((folder/"report.json").read_text())
            shard=report["shard"]
            if shard in seen or not 0<=shard<16:raise ValueError("Invalid shard")
            seen.add(shard); local=Counter()
            for line in (folder/"recovery.jsonl").read_text().splitlines():
                r=json.loads(line); h=r["hash"]; k=r["kind"]
                if not re.fullmatch("[0-9a-f]{64}",h) or int(h[:16],16)%16!=shard or k not in ("RECOVER","REDECODE") or r["status"]!="MACHINE_CANDIDATE" or not r["italian"].strip():raise ValueError("Invalid candidate")
                flags=json.dumps(r["flags"])
                db.execute("INSERT INTO recovery_candidate VALUES(?,?,?,?)",(h,k,r["italian"],flags));local[k]+=1
                for sid,loc in r["associations"]:
                    if source[sid]!=loc or (k=="RECOVER" and sid in covered) or (k=="REDECODE" and (sid,h) not in old):raise ValueError("Invalid source association")
                    db.execute("INSERT INTO recovery_association VALUES(?,?,?,?,?)",(h,k,locator[loc],sid,loc))
                    local["linked_"+k]+=1
                    (recovered if k=="RECOVER" else redecoded).add((sid,h))
            for k,v in local.items():
                if report["counts"].get(k)!=v:raise ValueError("Report mismatch")
            counts.update(local)
        if seen!=set(range(16)):raise ValueError("Missing shards")
        if redecoded!=old:raise ValueError("Flagged association reconciliation failed")
        counts["unique_recovered_senses"]=len({s for s,h in recovered})
        counts["remaining_missing_senses"]=scalar("SELECT count(*) FROM ls.sense")-len(covered)-counts["unique_recovered_senses"]
        # Add recovery candidates only to previously empty senses, retain explicit draft status.
        db.execute("""INSERT INTO sense_text(sense_id,lang,text,text_role,review_status,document_id,locator)
          SELECT a.sense_id,'it',c.italian,'translation','draft',?,a.locator FROM recovery_association a JOIN recovery_candidate c USING(hash,kind)
          WHERE a.kind='RECOVER'""",(doc,))
        counts["recovered_texts_added"]=db.execute("SELECT changes()").fetchone()[0]
        # Independent morphological identities: no automatic association to ambiguous dictionary entries.
        db.executescript("""
        CREATE TABLE morphology_lexeme(id TEXT PRIMARY KEY,lemma_candidate TEXT,search_key TEXT,pos TEXT);
        INSERT INTO morphology_lexeme SELECT * FROM m.lexeme;
        CREATE TABLE morphology_cell(id TEXT PRIMARY KEY,ud TEXT,unimorph TEXT,pos TEXT);
        INSERT INTO morphology_cell SELECT * FROM m.cell;
        CREATE TABLE morphology_form(id TEXT PRIMARY KEY,lexeme TEXT REFERENCES morphology_lexeme(id),cell TEXT REFERENCES morphology_cell(id),surface TEXT,search_key TEXT,frequency INTEGER);
        INSERT INTO morphology_form SELECT id,lexeme,cell,surface,search_key,frequency FROM m.form WHERE search_key IS NOT NULL;
        CREATE INDEX morphology_search ON morphology_form(search_key);
        CREATE INDEX morphology_paradigm ON morphology_form(lexeme,cell);
        CREATE TABLE morphology_entry_candidate(lexeme TEXT REFERENCES morphology_lexeme(id),entry_id INTEGER REFERENCES entry(id),PRIMARY KEY(lexeme,entry_id));
        """)
        db.execute("""INSERT INTO morphology_entry_candidate
        SELECT m.lexeme,es.entry_id FROM m.entry_candidate m JOIN ls.entry_source ss ON ss.entry_id=m.ls_entry_id JOIN entry_source es ON es.locator=ss.locator AND es.document_id=?""",(doc,))
        counts["morphology_analyses"]=scalar("SELECT count(*) FROM morphology_form")
        counts["original_analyses"]=scalar("SELECT count(*) FROM form")
        counts["gross_analyses"]=counts["morphology_analyses"]+counts["original_analyses"]
        counts["morphology_links"]=scalar("SELECT count(*) FROM morphology_entry_candidate")
        counts["ambiguous_morphology_lexemes"]=scalar("SELECT count(*) FROM (SELECT lexeme FROM morphology_entry_candidate GROUP BY lexeme HAVING count(*)>1)")
        counts["unlinked_morphology_lexemes"]=scalar("SELECT count(*) FROM morphology_lexeme WHERE id NOT IN (SELECT lexeme FROM morphology_entry_candidate)")
        counts["distinct_surface_keys_union"]=scalar("SELECT count(*) FROM (SELECT search_key FROM morphology_form UNION SELECT search_key FROM form)")
        counts["italian_texts"]=scalar("SELECT count(*) FROM sense_text WHERE lang='it'")
        counts["senses_with_italian"]=scalar("SELECT count(DISTINCT sense_id) FROM sense_text WHERE lang='it'")
        counts["verified_recovery"]=0
        if counts["morphology_analyses"]!=scalar("SELECT count(*) FROM m.form WHERE search_key IS NOT NULL") or counts["morphology_links"]!=scalar("SELECT count(*) FROM m.entry_candidate"):raise ValueError("Morphology reconciliation failed")
        if db.execute("PRAGMA foreign_key_check").fetchone() or scalar("PRAGMA integrity_check")!="ok":raise ValueError("Integrity failed")
        db.execute("UPDATE build_metadata SET value='b081-experimental' WHERE key='demo_version'")
        start=time.perf_counter()
        for word in ("amabamus","rosae","erant","fecerunt","bellorum")*100:
            db.execute("SELECT lexeme,cell FROM morphology_form WHERE search_key=?",(word,)).fetchall()
        counts["500_morphology_queries_ms"]=round((time.perf_counter()-start)*1000,2)
    result={"status":"STAGING_ONLY","counts":dict(counts),"integrity":"ok","database_bytes":a.db.stat().st_size,"limitations":["Rerendered translations preserved as alternatives, not automatically selected.","Recovered glosses remain unreviewed.","Morphology lookup tables are independent of existing app form table; UI integration pending.","No public deployment."]}
    a.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
