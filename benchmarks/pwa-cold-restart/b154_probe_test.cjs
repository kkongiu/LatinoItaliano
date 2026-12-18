'use strict';
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const script=fs.readFileSync(require('node:path').join(__dirname,'b154_worker_probe.js'),'utf8');
async function exercise({entry,found=true,message='B154_READ_OFFLINE_CACHE'}){
  let handler,reply,done,opens=0;
  vm.runInNewContext(script,{
    self:{addEventListener:(type,fn)=>{assert.equal(type,'message');handler=fn;}},
    URL,CACHE:'ci-cache',FILES:['index.html','assets/assets/learning-demo.sqlite'],
    scope:'https://example.test/LatinoItaliano/',
    caches:{keys:async()=>found?['ci-cache']:[],open:async key=>{
      opens++; assert.equal(key,'ci-cache');
      return {keys:async()=>entry?[1,2]:[],match:async u=>{
        assert.equal(u,'https://example.test/LatinoItaliano/assets/assets/learning-demo.sqlite');
        return entry?{headers:new Headers({'content-length':'314'})}:null;
      }};
    }}
  });
  handler({data:message,ports:[{postMessage:x=>reply=JSON.parse(JSON.stringify(x))}],waitUntil:p=>done=p});
  await done;
  return {reply,opens};
}
(async()=>{
  assert.deepEqual(await exercise({entry:true}),{reply:{cacheName:'ci-cache',entries:2,expectedEntries:2,assetPresent:true,length:'314'},opens:1});
  assert.deepEqual(await exercise({entry:false}),{reply:{cacheName:'ci-cache',entries:0,expectedEntries:2,assetPresent:false,length:null},opens:1});
  assert.deepEqual(await exercise({entry:false,found:false}),{reply:{cacheName:'ci-cache',entries:0,expectedEntries:2,assetPresent:false,length:null},opens:0});
  assert.deepEqual(await exercise({entry:true,message:'wrong'}),{reply:undefined,opens:0});
  console.log('B154 worker probe fixtures passed');
})().catch(e=>{console.error(e);process.exit(1);});
