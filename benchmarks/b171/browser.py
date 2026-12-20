"""Reproduce B171 in Chromium through the unmodified form and rendered cards."""
import functools, http.server, json, shutil, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
site, base, candidate, protocol, chrome = [Path(p).absolute() for p in sys.argv[1:]]
p = json.loads(protocol.read_bytes())
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for slot, app in [('baseline',base),('candidate',candidate)]:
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
            for slot in ['baseline','candidate']:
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
            out = {'version':browser.version,'development':{},'nonempty_controls':0}
            for query, lemma in p['positive_development'].items():
                a,b=(lookup(page,query) for page in pages.values())
                assert b[0][0]==lemma and 'Rinvio:' in b[0][1]
                assert [row for row in b if row[0]!=lemma]==a
                out['development'][query]=[len(a),len(b)]
            for query in p['novel_query_controls']+p['prior_regressions']:
                a,b=(lookup(page,query) for page in pages.values())
                assert a==b, query
                out['nonempty_controls'] += int(bool(a) and query in p['novel_query_controls'])
            for query in p['forward']:
                a,b=(lookup(page,query,'la') for page in pages.values())
                assert a==b and a, query
            a,b=(lookup(page,'amabamus','morph') for page in pages.values())
            assert a==b and a
            for page in pages.values():
                page.locator('#new').click()
                page.locator('#status').get_by_text('35 voci',exact=True).wait_for()
            a,b=(page.locator('#results article').all_inner_texts() for page in pages.values())
            assert a==b and len(a)==35
            assert out['nonempty_controls']==12 and not errors
            print(json.dumps(out,ensure_ascii=False,indent=2))
