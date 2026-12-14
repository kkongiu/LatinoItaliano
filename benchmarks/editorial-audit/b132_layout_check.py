"""Audit the exact B132 candidate ZIP without exporting OCR text."""
import argparse, collections, hashlib, json, re, xml.etree.ElementTree as ET, zipfile

PIN='4ef8f4857d791fc8a1b27ca8b60705be8aa9fe56fa023c47d65c9fe2a86623b9'
IDS={'dizionariolatino00calouoft','dizionarioitalia00calo','dizionariolatino02geor'}
def ordinal(name):
    m=re.fullmatch(r'.*_(\d+)\.djvu',name or '')
    if m is None: raise ValueError(f'Unrecognized DjVu page key: {name!r}')
    return int(m[1])

def layout(stream):
    pages={}; counts=collections.Counter(); conf=collections.Counter()
    for _,obj in ET.iterparse(stream,events=('end',)):
        if obj.tag!='OBJECT':continue
        page=ordinal(obj.get('usemap')); assert page not in pages
        width,height=(int(obj.get(k)) for k in ('width','height'))
        words=obj.findall('.//WORD')
        lines=obj.findall('.//LINE')
        columns=obj.findall('.//PAGECOLUMN')
        pages[page]=(width,height)
        counts.update({'pages':1,'pages_with_words':bool(words),'words':len(words),'lines':len(lines),'zones':len(columns)})
        for w in words:
            coords=[int(x) for x in w.get('coords','').split(',')]
            if len(coords)!=4: raise ValueError('Malformed bounding box')
            x0,y0,x1,y1=coords
            counts['bounds_invalid']+=not(0<=x0<=x1<=width and 0<=y1<=y0<=height)
            counts['zero_area_boxes']+=x0==x1 or y0==y1
            q=w.get('x-confidence')
            conf[q or 'missing']+=1
        obj.clear()
    return dict(counts),pages,dict(sorted(conf.items()))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('zip');a=p.parse_args()
    with open(a.zip,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==PIN
    result=[]
    with zipfile.ZipFile(a.zip) as z:
        records=json.loads(z.read('report.json')); assert len(records)==3 and {r['identifier'] for r in records}==IDS
        for r in records:
            i=r['identifier']; m=json.loads(z.read(i+'.metadata.json'))['metadata']
            assert m['identifier']==i and r['status']=='acquired_ocr'
            for f in r['files']:
                assert z.getinfo(f['name']).file_size==f['bytes']
                with z.open(f['name']) as s:assert hashlib.file_digest(s,'sha256').hexdigest()==f['sha256']
            with z.open(i+'_djvu.xml') as f:counts,pages,conf=layout(f)
            with z.open(i+'_scandata.xml') as f:
                xml=ET.parse(f)
                scans={int(x.get('leafNum')):(int(x.findtext('cropBox/w', '0')),
                      int(x.findtext('cropBox/h','0')),x.findtext('addToAccessFormats')) for x in xml.findall('.//pageData/page')}
            scan=set(scans)
            assert scan
            offsets={}
            for offset in (-1,0,1):
                matched=[k for k in pages if k+offset in scan]
                offsets[str(offset)]=dict(overlap=len(matched),
                    exact_dimensions=sum(pages[k]==scans[k+offset][:2] for k in matched),
                    excluded_scans=sum(scans[k+offset][2]=='false' for k in matched))
            result.append(dict(identifier=i,year=m.get('date'),status='candidate_for_validation_only',
                 layout=counts,djvu_ordinals=[min(pages),max(pages)],scan_leaf_range=[min(scan),max(scan)],
                 scan_leaves=len(scan),ordinal_offset_overlap=offsets,confidence_bins=conf,
                 metadata_rights=m.get('rights'),metadata_license=m.get('licenseurl'),
                 possible_copyright_status=m.get('possible-copyright-status')))
    print(json.dumps(dict(zip_sha256=PIN,manifest_files_verified=9,volumes=result),indent=2,ensure_ascii=False))
if __name__=='__main__':main()
