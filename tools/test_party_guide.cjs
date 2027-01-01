// Exercise the shared HUD against a deterministic snapshot clock and the built town layout.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const manifest = require('../client/Builds/WebGL/town.json');
const source = fs.readFileSync(require.resolve('../client/WebBoot/view.js'),'utf8');
let now = 0;
const {view} = vm.runInNewContext(source.replace('export function view(', 'function view(')+'\n;({view})',
  {Date:{now:()=>now}});
const values=new Map();
const storage={getItem:k=>values.get(k),setItem:(k,v)=>values.set(k,v)};
function boot() {
  const c={style:{},focus(){},setPointerCapture(){},getBoundingClientRect:()=>({left:0,top:0,width:1920,height:1080})};
  const events={addEventListener(){}},labels=[];
  const ctx=new Proxy({fillText:value=>labels.push(value)}, {get:(o,k)=>o[k]||(()=>{})});
  view({manifest,c,ctx,events,art:{},storage,navigator:{},local:true,playSound(){},
    network:()=>({stop(){}}),cityGate:(cities,art,dialog,close)=>({cancel:close,travel(id,done){close();done();}})})();
  const tap=(clientX,clientY)=>c.onpointerdown({clientX,clientY,pointerId:1,preventDefault(){}});
  return {tap,battle:()=>tap(1330,650),leave:()=>tap(1610,65),skip:()=>tap(1610,160),frame(ms,x=1,state='alive',placed=false) {
    now=ms;labels.length=0;
    const user_id='local_player';
    events.linghuTown.render({mode:'classic_pvp',phase:'playing',remaining_sec:175,tick:10,
      players:[{user_id,x,y:1,hero_id:'guan_yu',state,needles:1}],bubbles:placed?[{owner_id:user_id,grid_x:1,grid_y:1}]:[]});
    return labels.join(' ');
  }};
}
let a=boot();
a.battle();
assert.match(a.frame(0),/1\/4/);
assert.match(a.frame(500,2),/2\/4/);
assert.match(a.frame(1000,2,'alive',true),/放泡成功/);
assert.match(a.frame(1500,2,'trapped'),/点金针自救/);
a.leave();
assert.equal(values.size,0,'leaving early must not mark complete');
a.battle();
assert.match(a.frame(2000),/1\/4/);
assert.match(a.frame(11000),/2\/4/);
assert.match(a.frame(23000),/3\/4/);
assert.match(a.frame(35000),/4\/4/);
assert.match(a.frame(46999),/跳过引导/);
assert.equal(values.size,0);
assert.doesNotMatch(a.frame(47000),/跳过引导/);
assert.equal(values.size,1);
a=boot();
a.battle();
assert.doesNotMatch(a.frame(49000),/跳过引导/);
a.leave();
a.tap(1380,890);a.tap(1390,855);
assert.match(a.frame(50000),/1\/4/);
a.skip();
assert.doesNotMatch(a.frame(50001),/跳过引导/);
values.clear();
a=boot();a.battle();a.frame(51000);a.skip();
assert.equal(values.size,1);
console.log('GUIDE_OK movement, bubble, trap, four phases, 44999/45000 ms, leave, skip, reload, replay');
