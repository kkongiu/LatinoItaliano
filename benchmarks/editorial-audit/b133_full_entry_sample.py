"""Generate an image-first worksheet for full dictionary entries; no OCR access."""
import argparse, hashlib, json, zipfile
from pathlib import Path
from b133_headword_check import PIN, access_map

EDITIONS={
 "dizionariolatino00calouoft":(32,1450,{382,808,1374,64,766,1466,131,132,658,659,1057,1058}),
 "dizionariolatino02geor":(32,1450,{221,595,1376,92,93,605,606,1195,1196}),
 "dizionarioitalia00calo":(32,760,{168,307,541,533,534}),
}
SLOTS=[("ordinary-early","ordinary",0),("ordinary-mid","ordinary",1),("ordinary-late","ordinary",2),
       ("column-boundary","column",0),("page-boundary","page",2)]
FIELDS=["headword","span","meaning","examples_vs_citations"]
def workbook(z):
    all_windows=[]
    for ed,(lo,hi,excluded) in EDITIONS.items():
        seen=set(excluded)
        layout=access_map(z,ed)
        for tag,group,stratum in SLOTS:
            left=lo+(hi-lo+1)*stratum//3
            right=lo+(hi-lo+1)*(stratum+1)//3-1
            eligible=[p for p in range(left,right+1) if p+1<len(layout) and all(j not in seen for j in (p,p+1))]
            if not eligible:raise ValueError("Empty stratum")
            digest=hashlib.sha256(f"B133-FULL/2026-12-14/v1/{ed}/{tag}".encode()).digest()
            n=eligible[int.from_bytes(digest[:8],"big")%len(eligible)]
            seen.update((n,n+1))
            candidates=[{"slot":f"{ed}/{tag}/{i}","checks":dict.fromkeys(FIELDS),"status":"unreviewed"} for i in range(1,5)]
            all_windows.append(dict(edition=ed,window=tag,group=group,bookreader_pages=[n,n+1],
                 djvu_leaves=[layout[n][0],layout[n+1][0]],range=[left,right],entries=candidates))
    return dict(schema=1,design="image-first full-entry diagnostic",verified_entries=0,planned_entries=60,
       planned_checks=240,source_zip_sha256=PIN,windows=all_windows)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);args=p.parse_args()
    with args.archive.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=PIN:p.error("Unexpected B132 ZIP")
    with zipfile.ZipFile(args.archive) as z:sheet=workbook(z)
    print(json.dumps(sheet,indent=2))
if __name__=="__main__":main()
