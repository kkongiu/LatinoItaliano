"""Reproduce B171 in Chromium through the unmodified form and rendered cards."""
import functools, http.server, json, shutil, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
site, base, previous, candidate, protocol, chrome = [Path(p).absolute() for p in sys.argv[1:]]
p = json.loads(protocol.read_bytes())
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for slot, app in [('baseline',base),('previous',previous),('candidate',candidate)]:
        shutil.copytree(site,root/slot,copy_function=shutil.copyfile)
        shutil.copyfile(app, root/slot/'app.js')
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, fmt, *args): pass
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=tmp)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=str(chrome),args=['--no-sandbox'])
            pages = {}
            errors = []
            for slot in ['baseline','previous','candidate']:
                page = browser.new_page(viewport={'width':768,'height':1024})
                page.on('pageerror',lambda error: errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}/{slot}/')
                page.locator('#status').get_by_text('35 voci',exact=True).wait_for()
                pages[slot]=page
            def lookup(page, query, mode='it'):
                page.locator('#dir').select_option(mode)
                page.locator('#q').fill(query)
                page.get_by_role('button',name='Cerca',exact=True).click()
                page.wait_for_function("!['Ricerca…','Caricamento…'].includes(document.querySelector('#status').textContent)")
                assert not page.locator('#status').inner_text().startswith('Dati non')
                return page.locator('#results article').evaluate_all("aa=>aa.map(a=>[a.querySelector('h3').textContent,a.innerText])")
            out = {'version': browser.version, 'development': {}, 'new_queries': {}, 'full_sets_equal_for_new_queries': True}
            def rank(rows, targets):
                for i, row in enumerate(rows,1):
                    if row[0] in targets: return i
                return None
            def rows_and_count(page, query):
                rows=lookup(page, query)
                status=page.locator('#status').inner_text()
                import re
                m=re.match(r'(\d+) voc',status)
                count=int(m.group(1)) if m else 0
                return rows,count
            for key in ('development','new_queries'):
                for query, targets in p[key].items():
                    samples=[rows_and_count(page,query) for page in pages.values()]
                    a,b,c=(rows for rows,_ in samples)
                    counts=[n for _,n in samples]
                    assert counts[1]==counts[2], query
                    if key=='new_queries':
                        assert counts[0]==counts[2], query
                        if counts[0]<=60: assert sorted(a)==sorted(c),query
                        else: out['full_sets_equal_for_new_queries']=False
                    out[key][query]={'target_rank':[rank(rows, targets) for rows,_ in samples],
                                     'first_five':[[r[0] for r in rows[:5]] for rows,_ in samples],
                                     'counts':counts}
                    if query=='terrore':
                        assert [row[0] for row in c[:2]]==['formido','terror']
                        assert c[2][0]=='pavor' and 'Rinvio:' in c[2][1]
            for query in p['negative']:
                assert all(not lookup(page,query) for page in pages.values()), query
            for query in p['forward']:
                a,b,c=(lookup(page,'hosanna' if query=='osanna' else query,'la') for page in pages.values())
                assert a==b==c and a,query
            a,b,c=(lookup(page,'amabamus','morph') for page in pages.values())
            assert a==b==c and a
            for page in pages.values():
                page.locator('#new').click()
                page.locator('#status').get_by_text('35 voci',exact=True).wait_for()
            a,b,c=(page.locator('#results article').all_inner_texts() for page in pages.values())
            assert a==b==c and len(a)==35
            assert not errors,errors
            print(json.dumps(out,ensure_ascii=False,indent=2))
