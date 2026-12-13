const params=new URLSearchParams(location.search);
const variant=params.get('variant')||'baseline',allowImport=params.get('offline')!=='1';
const worker=new Worker('./store.mjs',{type:'module'});
const waiting=new Map();let next=0;
worker.onmessage=e=>{
 const {id,result,error}=e.data,cb=waiting.get(id);if(!cb)return;
 waiting.delete(id);if(error)cb.reject(Error(error));else cb.resolve(result);
};
worker.onerror=e=>{for(const cb of waiting.values())cb.reject(Error(e.message));waiting.clear();};
function request(action){
 const id=++next;
 return new Promise((resolve,reject)=>{waiting.set(id,{resolve,reject});worker.postMessage({id,action,variant,allowImport});});
}
window.closeStore=async()=>{await request('close');worker.terminate();};
const status=document.querySelector('#status'),result=document.querySelector('#result'),button=document.querySelector('#search');
try{
 await navigator.serviceWorker.register('./sw.js');await navigator.serviceWorker.ready;
 const r=await request('open');window.benchResult=r;result.textContent=JSON.stringify(r,null,2);status.textContent='Verified local dictionary';button.disabled=false;
 button.onclick=async()=>{window.lookupResult=await request('lookup');result.textContent=JSON.stringify(window.lookupResult,null,2);};
}catch(e){window.problem=String(e);status.textContent=window.problem;}
