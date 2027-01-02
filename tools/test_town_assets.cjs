// Exercise the real first-frame loader with controlled image decode failures.
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const source=fs.readFileSync(require.resolve('../client/WebBoot/town.js'),'utf8')
  .replace(/^import .*$/gm,'').replace('export async function start','async function start');
async function run(failures) {
  let peak=0,active=0,shown=0;
  const hits=new Map(),art=Object.fromEntries(Array.from({length:21},(_,i)=>[i,''+i]));
  class Image {
    async decode(){
      hits.set(this.src,(hits.get(this.src)||0)+1);
      peak=Math.max(++active,peak);
      await new Promise(resolve=>setImmediate(resolve));
      active--;
      if(this.src==='17'&&hits.get(this.src)<=failures) throw Error('image unavailable');
    }
  }
  const start=vm.runInNewContext(source+'\nstart',{
    Image,fetch:async()=>({json:async()=>({art,sounds:{}})}),
    document:{getElementById:()=>({getContext:()=>({})}),fonts:{load:async()=>{}}},
    window:{},navigator:{},localStorage:{},network:{},cityGate:{},location:{},URLSearchParams,
    setTimeout:fn=>setImmediate(fn),view:({art:ready})=>{assert.equal(Object.keys(ready).length,21);shown++;}
  });
  if(failures>2) await assert.rejects(start,/image unavailable/);
  else await start();
  assert.equal(peak,4);
  assert.equal(hits.get('17'),Math.min(3,1+failures));
  for (const [id,n] of hits) if(id!=='17')assert.equal(n,1);
  assert.equal(shown,failures>2?0:1);
}
(async()=>{for(const n of [0,1,2,3])await run(n);console.log('TOWN_ASSET_RETRY_OK');})()
  .catch(e=>{console.error(e);process.exitCode=1;});
