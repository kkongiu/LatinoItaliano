const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--no-sandbox']});
 try{
  const c=await b.newContext({offline:true,viewport:{width:375,height:720}});
  const p=await c.newPage();await p.setContent(await fs.readFile(process.argv[2],'utf8'));
  assert.equal(await p.getByRole('heading',{name:'Accezioni senza glossa italiana'}).count(),1);
  assert.equal(await p.getByRole('row').count(),224);
  assert.equal(await p.getByRole('columnheader').count(),7);
  const hits=p.getByRole('row').filter({has:p.getByRole('cell',{name:'35137',exact:true})});
  assert.equal(await hits.count(),1);
  assert.match(await hits.innerText(),/Nessuna glossa italiana nella voce/);
  await p.keyboard.press('Tab');
  assert.equal(await p.locator(':focus').getAttribute('aria-label'),'Elenco editoriale');
  assert.ok(await p.getByRole('region').evaluate(r=>r.scrollWidth>r.clientWidth));
  console.log(JSON.stringify({version:b.version(),offline:true,width:375,rows:223,headers:7,necIdentity:35137,keyboardFocus:true,mobileScrollable:true}));
 }finally{await b.close();}
})().catch(err=>{console.error(err);process.exit(1);});
