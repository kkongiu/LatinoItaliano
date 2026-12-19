const {chromium}=require('playwright');
const path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--no-sandbox']});
 try{
  for(const viewport of [{width:1280,height:800},{width:375,height:720}]){
   const ctx=await b.newContext({viewport,offline:true});
   const p=await ctx.newPage();await p.goto(pathToFileURL(path.resolve(process.argv[2])).href);
   const count=()=>p.getByRole('heading',{level:2}).count();
   assert.equal(await count(),29);
   const search=p.getByRole('searchbox');
   for(const [q,lemma] of [['scutagium','scutagium'],['feudo','feodum'],['maranatha','maranatha'],['osanna','hosanna'],['IVSTICIARIVS','justiciarius']]){
    await search.fill(q);assert.ok(await p.getByRole('heading',{name:lemma,exact:true}).isVisible());
   }
   await search.fill('qatvvzzz');assert.equal(await count(),0);
   await search.fill('');await p.getByLabel('Registro').selectOption({label:'Biblico'});assert.equal(await count(),7);
   await p.getByLabel('Registro').selectOption({label:'Medievale'});assert.equal(await count(),22);
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await ctx.close();
  }
  console.log('Offline file passed search, filters, and mobile layout in Chromium');
 } finally {await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
