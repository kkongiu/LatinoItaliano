"""Coordinate-bounded check of private image-first headword annotations; no OCR export."""
import argparse, hashlib, json, re, unicodedata, xml.etree.ElementTree as ET, zipfile
from pathlib import Path
PIN='4ef8f4857d791fc8a1b27ca8b60705be8aa9fe56fa023c47d65c9fe2a86623b9'

def normalized(s):
    # Keep letters including j/v distinct, casefold, remove vowel marks and outer punctuation.
    return ''.join(c for c in unicodedata.normalize('NFD',s.strip().casefold()) if not unicodedata.combining(c)).strip('.,;:()[]!-“”')

def inspect(z, edition, leaves):
    with z.open(edition+'_djvu.xml') as f:
        for _,obj in ET.iterparse(f,events=('end',)):
            if obj.tag!='OBJECT': continue
            leaf=int(re.search(r'_(\d+)\.djvu$',obj.attrib['usemap'])[1])
            if leaf in leaves:
                w,h=map(int,(obj.get('width'),obj.get('height')))
                lines={}; nums={'L':set(),'R':set()}
                for word in obj.findall('.//WORD'):
                    a,b,_,d=map(int,word.attrib['coords'].split(','))
                    t=(word.text or '').strip()
                    if (b+d)/2<.065*h and t.isascii() and t.isdigit():
                        nums['L' if a<w/2 else 'R'].add(int(t))
                for j,line in enumerate(obj.findall('.//LINE')):
                    words=line.findall('./WORD')
                    if not words: continue
                    a,b,_,d=map(int,words[0].attrib['coords'].split(','))
                    if .048*h <= (b+d)/2 <= .27*h:
                        side='L' if a<w/2 else 'R'
                        lines.setdefault(side,[]).append((j,normalized(words[0].text or '')))
                yield leaf,(nums,lines)
            obj.clear()

def access_map(z, edition):
    scans=ET.fromstring(z.read(edition+'_scandata.xml')).findall('.//pageData/page')
    included=[r for r in scans if r.findtext('addToAccessFormats')!='false']
    return [(int(r.attrib['leafNum']),int(r.findtext('cropBox/w')),int(r.findtext('cropBox/h'))) for r in included]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip',type=Path);p.add_argument('private_anchors',type=Path);p.add_argument('printed_headers',type=Path);p.add_argument('scan_fingerprints',type=Path);args=p.parse_args()
    with args.zip.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=PIN: p.error('Unexpected B132 ZIP')
    by_edition={}
    for l in args.private_anchors.read_text().splitlines():
        edi,leaf,side,head=l.split()
        targets=by_edition.setdefault(edi,{}).setdefault(int(leaf),{})
        if side not in ('L','R') or side in targets: p.error('Invalid or duplicate annotation')
        targets[side]=head
    headers={(ed,int(leaf)):(int(a),int(b)) for ed,leaf,a,b in (l.split() for l in args.printed_headers.read_text().splitlines())}
    scans={(r['edition'],r['n']):(r['width'],r['height']) for r in json.loads(args.scan_fingerprints.read_text())}
    out=[]
    with zipfile.ZipFile(args.zip) as z:
        for ed,leaves in by_edition.items():
            mapping=access_map(z,ed)
            leaf_map={n:mapping[n][0] for n in leaves}
            results=dict(inspect(z,ed,set(leaf_map.values())))
            for leaf,sides in leaves.items():
                printed=headers[ed,leaf]
                candidate=leaf_map[leaf]
                matched=candidate if candidate in results and tuple(mapping[leaf][1:])==scans[ed,leaf] else None
                nums=results[matched][0] if matched is not None else {'L':set(),'R':set()}
                corroborated=printed[0] in nums['L'] and printed[1] in nums['R']
                for side,head in sides.items():
                    candidates=[] if matched is None else [j for j,t in results[matched][1].get(side,[]) if t==normalized(head)]
                    out.append(dict(edition=ed,bookreader_n=leaf,djvu_leaf=matched,printed_columns=printed,printed_pair_corroborated=corroborated,side=side,outcome=(
                        'unverified_alignment' if matched is None else 'visual_negative_not_scored' if head=='-' else
                        'unique_line_start' if len(candidates)==1 else 'ambiguous_line_start' if candidates else 'no_exact_line_start'),
                        ocr_line_ordinals=(candidates if head!='-' else [])))
    print(json.dumps(dict(annotation_sha256=hashlib.sha256(args.private_anchors.read_bytes()).hexdigest(),results=out),indent=2))
if __name__=='__main__':main()
