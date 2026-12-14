"""Audit visually identified OCR lines on the pinned B132 snapshot; omit source text."""
import argparse, collections, hashlib, json, xml.etree.ElementTree as ET, zipfile
from pathlib import Path
from b133_headword_check import PIN, normalized, access_map

def classify(words, head, first, count, visual_side, width):
    if not (0 <= first < len(words) and 1 <= count <= len(words)-first):
        raise ValueError('bad manually selected span')
    parsed=''.join(normalized(word.text or '') for word in words[first:first+count])
    want=normalized(head)
    x=int(words[0].attrib['coords'].split(',')[0])
    fixed_side='L' if x<width/2 else 'R'
    if parsed==want:
        if count>1: return 'exact_after_token_join'
        if first>0: return 'exact_after_ocr_leading_noise'
        if fixed_side!=visual_side:return 'exact_rejected_by_midpoint'
        return 'exact_other'
    if count>1:return 'fragmented_and_nonmatching'
    return 'nonmatching_head_token'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip',type=Path);p.add_argument('previous',type=Path);p.add_argument('positions',type=Path);p.add_argument('private_anchors',type=Path)
    a=p.parse_args()
    with a.zip.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=PIN:p.error('unexpected B132 ZIP')
    previous=json.loads(a.previous.read_text())
    if hashlib.sha256(a.private_anchors.read_bytes()).hexdigest()!=previous['annotation_sha256']:p.error('annotation mismatch')
    task={(r['edition'],r['bookreader_n'],r['side']):r['djvu_leaf'] for r in previous['results'] if r['outcome']=='no_exact_line_start'}
    anchors={(ed,int(n),side):value for ed,n,side,value in (l.split() for l in a.private_anchors.read_text().splitlines())}
    seen=set(); look=collections.defaultdict(lambda:collections.defaultdict(list))
    for ed,n,leaf,side,yy,j,first,count in (l.split() for l in a.positions.read_text().splitlines()):
        n,leaf,j,first,count=map(int,(n,leaf,j,first,count))
        k=(ed,n,side)
        if k in seen or task.get(k)!=leaf: p.error('position absent or duplicate')
        seen.add(k); look[ed][leaf].append((n,side,float(yy),j,first,count))
    if seen!=set(task):p.error('incomplete disagreement sample')
    out=[]
    with zipfile.ZipFile(a.zip) as z:
        for ed,leaves in look.items():
            mapping=access_map(z,ed)
            with z.open(ed+'_djvu.xml') as f:
                for _,obj in ET.iterparse(f,events=('end',)):
                    if obj.tag!='OBJECT':continue
                    leaf=int(obj.attrib['usemap'].split('_')[-1].split('.')[0])
                    if leaf in leaves:
                        w,h=int(obj.get('width')),int(obj.get('height'))
                        for n,side,yy,j,first,count in leaves[leaf]:
                            line=obj.findall('.//LINE')[j]; words=line.findall('./WORD')
                            x,b,_,d=map(int,words[0].attrib['coords'].split(','))
                            dist=abs((b+d)/2/h-yy)
                            if dist>.015 or mapping[n]!=(leaf,w,h):p.error('visual position and OCR do not align')
                            out.append(dict(edition=ed,bookreader_n=n,djvu_leaf=leaf,side=side,visual_y=yy,ocr_line=j,
                                            ocr_first_word_x=x,width=w,span_start=first,span_words=count,
                                            status=classify(words,anchors[ed,n,side],first,count,side,w)))
                    if leaf>=max(leaves):break
                    obj.clear()
    if len(out)!=len(task):p.error('missing OCR pages')
    print(json.dumps(dict(results=out,counts=dict(collections.Counter(r['status'] for r in out))),indent=2))
if __name__=='__main__':main()
