"""Align frozen visual starts to B132 DjVu lines before comparing the spelling.
Public report is text-free. Diagnostic --private is for local review only.
"""
import argparse, collections, hashlib, json, re, statistics, unicodedata, xml.etree.ElementTree as ET, zipfile
from pathlib import Path
PIN="4ef8f4857d791fc8a1b27ca8b60705be8aa9fe56fa023c47d65c9fe2a86623b9"
def access_map(z,edition):
 scans=ET.fromstring(z.read(edition+"_scandata.xml")).findall(".//pageData/page")
 return [(int(r.attrib["leafNum"]),int(r.findtext("cropBox/w")),int(r.findtext("cropBox/h"))) for r in scans if r.findtext("addToAccessFormats")!="false"]
VERS="b133-frozen-alignment-v1"
def sha(path):
 with Path(path).open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()
def norm(s):
 value="".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c))
 start,end=0,len(value)
 while start<end and not value[start].isalnum():start+=1
 while end>start and not value[end-1].isalnum():end-=1
 return value[start:end]
def split_prefix(words):
 if not words:return words,None
 m=re.fullmatch(r"([0-9]+)[.):]?",words[0])
 if m:return words[1:],int(m[1])
 m=re.fullmatch(r"([0-9]+)[.):]([^0-9].*)",words[0])
 if m:return [m[2],*words[1:]],int(m[1])
 return words,None
def gutter(starts):
 l,r=.1,.55
 for _ in range(12):
  mid=(l+r)/2
  left=[x for x in starts if x<mid];right=[x for x in starts if x>=mid]
  if not left or not right:raise ValueError("two columns cannot be located")
  l,r=statistics.median(left),statistics.median(right)
 if not(.01<l<.33 and .38<r<.70 and r-l>.25):raise ValueError(f"unusual layout starts {l},{r}")
 # This demarcates start positions, not the inner right margin of left-column words.
 return (l+r)/2,l,r
def parse_lines(obj):
 w,h=int(obj.get("width")),int(obj.get("height"))
 raw=[];xs=[]
 for j,line in enumerate(obj.findall(".//LINE")):
  data=[]
  for word in line.findall("./WORD"):
   a,b,c,d=map(int,word.attrib["coords"].split(","))
   if word.text and word.text.strip():data.append((a/w,min(b,d)/h,max(b,d)/h,word.text.strip()))
  if not data:continue
  x,y,_,_=data[0]
  if .065<=y<=.91:xs.append(x)
  raw.append((j,data))
 mid,_,_=gutter(xs)
 out={"L":[],"R":[]}
 for j,words in raw:
  x,y,_,_=words[0]
  side="L" if x<mid else "R"
  first=words[:4]
  top=min(r[1] for r in first)
  center=statistics.median((r[1]+r[2])/2 for r in first)
  out[side].append(dict(line=j,top=top,center=center,x=x,words=[z[3] for z in words]))
 return (w,h),out
def candidates(lines,pos):
 y=pos[2]
 # Geometry only. Neither spelling nor a homonym marker can affect the ranking.
 ranked=sorted((r for r in lines[pos[1]] if abs(r["top"]-y)<=.018),key=lambda r:(abs(r["top"]-y),r["line"]))
 return ranked[:5]
def loading(z,m):
 out={}
 for ed in sorted({s["edition"] for s in m["scans"]}):
  targets={r["djvu_leaf"]:r for r in m["scans"] if r["edition"]==ed}
  mp=access_map(z,ed)
  with z.open(ed+"_djvu.xml") as f:
   for _,obj in ET.iterparse(f,events=("end",)):
    if obj.tag!="OBJECT":continue
    ix=int(re.search(r"_(\d+)\.djvu$",obj.attrib["usemap"])[1])
    if ix in targets:
     rec=targets[ix];n=rec["bookreader_page"];dims,lines=parse_lines(obj)
     if (ix,*dims)!=mp[n] or dims!=tuple(rec["dimensions"]):raise ValueError("alignment mismatch")
     out[ed,n]=lines
    obj.clear()
 if len(out)!=len(m["scans"]):raise ValueError("missing visual pages")
 return out
def main():
 a=argparse.ArgumentParser(description=__doc__)
 for name in ("source","manifest","labels"):a.add_argument(name,type=Path)
 a.add_argument("--private",action="store_true");a.add_argument("--selection",type=Path)
 q=a.parse_args();m=json.loads(q.manifest.read_text())
 if sha(q.source)!=PIN or sha(q.labels)!=m["labels_private_sha256"]:raise ValueError("source or gold digest mismatch")
 labels=json.loads(q.labels.read_text());pub=m["slots"];out=[]
 if len(labels)!=60 or len({r["slot"] for r in labels})!=60 or pub!=[{k:r[k] for k in ("slot","start","next_head","continuation")} for r in labels]:raise ValueError("gold/coordinates mismatch")
 with zipfile.ZipFile(q.source) as z:lookup=loading(z,m)
 sel=json.loads(q.selection.read_text()) if q.selection else {}
 for lab in labels:
  ed,win,ix=lab["slot"].split("/")
  cs={k:candidates(lookup[ed,lab[k][0]],lab[k]) for k in ("start","next_head")}
  if q.private:
   out.append({**lab,"candidates":{k:[{**r,"delta":round(r["top"]-lab[k][2],4),"sample":" ".join(r["words"][:9])} for r in v] for k,v in cs.items()}})
   continue
  verified=sel.get(lab["slot"])
  if verified is None:raise ValueError("missing review for "+lab["slot"])
  exact=None;state="unresolved";hmark=None
  for k in ("start","next_head"):
   chosen=verified[k]
   if chosen is None:continue
   if not any(r["line"]==chosen for r in cs[k]):raise ValueError("selected line outside geometric window")
   if k=="start":
    r=next(r for r in cs[k] if r["line"]==chosen)
    t,hmark=split_prefix(r["words"])
    off=verified.get("offset",0);n=verified.get("tokens",1)
    if off<0 or n not in (1,2,3) or off+n>len(t):raise ValueError("invalid span")
    actual="".join(norm(x) for x in t[off:off+n])
    exact=actual==norm(lab["lemma"])
    state=("exact_single" if n==1 and not off else "exact_recovered") if exact else "not_exact"
  out.append(dict(slot=lab["slot"],start_line=verified["start"],next_head_line=verified["next_head"],headword=state,
   homonym_marker=("exact" if hmark==lab["homonym"] else "not_exact") if lab["homonym"] is not None and exact is not None else "not_applicable" if lab["homonym"] is None else "unresolved",
   geometry_both_verified=verified["start"] is not None and verified["next_head"] is not None))
 print(json.dumps({"method":VERS,"gold_sha256":m["labels_private_sha256"],"rows":out},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
