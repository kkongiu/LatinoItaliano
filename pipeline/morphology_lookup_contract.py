#!/usr/bin/env python3
"""Reference implementation for source-isolated lookup, staging fixtures only.
Not a release gate or an authorizer of source redistribution."""
import sqlite3
from pathlib import Path
from dataclasses import dataclass
from collections import defaultdict
from audit_generated_forms import norm

SCHEMA="""CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE candidate(
    source_lemma_id TEXT NOT NULL,
    surface TEXT NOT NULL,
    form_key TEXT NOT NULL,
    lemma_original TEXT NOT NULL,
    lemma_key TEXT NOT NULL,
    pos TEXT NOT NULL,
    analysis_code TEXT NOT NULL,
    source_locator TEXT NOT NULL,
    PRIMARY KEY(source_lemma_id,surface,lemma_original,pos,analysis_code,source_locator));
CREATE INDEX candidate_form_idx ON candidate(form_key);
"""
@dataclass(frozen=True)
class Source:
    path: Path
    key: str
    snapshot: str
    family: str

def lookup(query,sources):
    """Return all identity-preserving candidates grouped by lemma key, never merged by lemma id.
    Explicitly distinguish unavailable sources from source-specific failures and unknown forms.
    """
    k=norm(query)
    if not k or not k.isalpha():raise ValueError("one alphabetic form required")
    if len({s.key for s in sources})!=len(sources):raise ValueError("duplicate source key")
    if any(s.family not in {"base","whitaker","lemlat"} for s in sources):raise ValueError("invalid family")
    result=defaultdict(list);statuses={}
    for s in sources:
        if not s.path.is_file():statuses[s.key]="unavailable";continue
        try:
            with sqlite3.connect(s.path.resolve().as_uri()+"?mode=ro",uri=True) as db:
                db.execute("PRAGMA query_only=ON")
                meta=dict(db.execute("SELECT key,value FROM metadata"))
                if (meta.get("source_key"),meta.get("snapshot"),meta.get("status"))!=(s.key,s.snapshot,"STAGING_ONLY"):
                    statuses[s.key]="metadata_mismatch";continue
                rows=list(db.execute("""SELECT source_lemma_id,surface,lemma_original,lemma_key,pos,analysis_code,source_locator
                                      FROM candidate WHERE form_key=?
                                      ORDER BY lemma_key,source_lemma_id,analysis_code,source_locator""",(k,)))
            # Validate entire response before adding a source.
            if any(not all(isinstance(v,str) and v for v in r) or norm(r[2])!=r[3] or norm(r[1])!=k for r in rows):
                statuses[s.key]="invalid_candidate";continue
            for ident,surf,lemma,lk,pos,code,loc in rows:
                result[lk].append({"source_key":s.key,"snapshot":s.snapshot,"source_family":s.family,
                    "source_lemma_id":ident,"surface":surf,"lemma_original":lemma,
                    "pos":pos,"analysis_code":code,"source_locator":loc})
            statuses[s.key]="ok" if rows else "no_candidate"
        except sqlite3.Error:
            statuses[s.key]="access_error"
    def rank(lk):
        families={r["source_family"] for r in result[lk]}
        return (-len(families),-int("base" in families),-int("whitaker" in families),lk)
    return {"form_key":k,"status":"candidates" if result else
            ("unknown" if statuses and all(v=="no_candidate" for v in statuses.values()) else "incomplete"),
            "source_status":statuses,"groups":[{"lemma_key":lk,"candidates":result[lk],
            "support_families":sorted({r["source_family"] for r in result[lk]})} for lk in sorted(result,key=rank)]}
