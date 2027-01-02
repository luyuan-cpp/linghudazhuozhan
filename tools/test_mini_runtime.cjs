// Run generated mini game entries with SDK stand-ins and the real loopback Go servers.
// No production endpoints, developer tool sessions or channel credentials are used.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {channel}=require('../client/MiniGame/channel.js');
const sleep=ms=>new Promise(done=>setTimeout(done,ms));
async function until(check,label) {
  for(let i=0;i<300;i++) {if(check())return;await sleep(50);}
  throw Error('Timeout: '+label);
}
async function auth(platform) {
  const cfg={platform,origin:'https://unit.example.invalid',appid:'unit'};
  let logins=0,requests=0;
  const verified={ok:true,token:'test-session',verified_channel:true,
    expires_at:Math.floor(Date.now()/1000)+300,profile:{platform,user_id:'ch_unit'}};
  const sdk={login(args) {
    logins++;
    if(platform==='minigame_douyin') assert.equal(args.force, true);
    args.success({code:'one-time',isLogin:true});
  },request(args) {
    requests++;
    assert.deepEqual(args.data,{platform,channel_app_id:cfg.appid,nickname:'灵葫道友',channel_ticket:'one-time'});
    assert.equal(args.url,cfg.origin+'/api/v1/auth/login');
    args.success({statusCode:200,data:verified});
  }};
  const service=channel(sdk,cfg);
  await Promise.all([service.login(),service.login()]);
  assert.equal(logins,1);assert.equal(requests,1);assert(service.loggedIn);
  for(const override of [
    {getAccountInfoSync:()=>({miniProgram:{appId:'wrong'}})},
    {login:p=>p.success({anonymousCode:'anonymous',isLogin:false})},
    {login:p=>p.fail({})},
    ...[{verified_channel:false},{token:''},{expires_at:1},
      {profile:{platform,user_id:'dev_local'}},{profile:{platform:'other',user_id:'ch_unit'}}]
      .map(change=>({request:p=>p.success({statusCode:200,data:{...verified,...change}})})),
    {request:p=>p.success({statusCode:401,data:{ok:false}})}
  ]) {
    const other=channel({...sdk,...override},cfg);
    await assert.rejects(()=>other.login());assert(!other.loggedIn);
  }
  let calls=0;
  const again=channel({...sdk,request:p=>++calls===1?p.fail({}):sdk.request(p)},cfg);
  await assert.rejects(()=>again.login());
  await again.login();
  assert(again.loggedIn);
  for(const candidate of ['ws://unit.example.invalid/ws','wss://unit.example.invalid.other/ws',
      'wss://unit.example.invalid/ws?x=1','wss://unit.example.invalid/ws']) {
    let connected=false;
    const authAndPlay=channel({...sdk,request(p) {
      if(p.url.endsWith('/login')) return sdk.request(p);
      assert.equal(p.header.Authorization,'Bearer test-session');
      const data={profile:{},room:{room_id:'unit'},battle_ws_url:candidate,ticket:'ticket'};
      p.success({statusCode:200,data:{ok:true,...data}});
    },connectSocket({url}) {
      connected=true;
      assert.equal(url,'wss://unit.example.invalid/ws?room_id=unit&ticket=ticket');
      return {onOpen(){},onMessage(){},onError(){},onClose(){},close(){}};
    }},cfg);
    if(candidate==='wss://unit.example.invalid/ws') {
      await authAndPlay.play('classic_pvp','main');assert(connected);authAndPlay.stop();
    } else {
      await assert.rejects(()=>authAndPlay.play('classic_pvp','main'),/unexpected battle service/);
      assert(!connected);
    }
  }
  const waiting=channel({...sdk,request(p) {
    if(p.url.endsWith('/login')) return sdk.request(p);
    p.success({statusCode:202,data:{ok:true,pending:p.data.pending}});
  }},cfg);
  assert((await waiting.api('rooms/rematch',{pending:true})).pending);
  await assert.rejects(()=>waiting.api('rooms/start',{pending:true}));
  await assert.rejects(()=>waiting.api('rooms/rematch',{pending:false}));
  console.log('MOCK_CHANNEL_OK',platform);
}

async function boot(label, name, launch) {
  const root=path.resolve(__dirname, '../client/Builds',label);
  const handlers={},packages=[],calls=[],messages=[],commands=[];
  let error, socket, latest, frames=0, hidden, uid;
  const ctx=new Proxy({fillText(text){messages.push(text);}}, {get:(o,k)=>o[k]||(()=>{})});
  const storage=new Map();
  let share,show;
  const sdk={
    getStorageSync:key=>storage.get(key),
    setStorageSync:(key,value)=>storage.set(key,value),
    getLaunchOptionsSync:()=>({query:launch}),
    onShow(fn){show=fn;},
    shareAppMessage(p){share=p;},
    getSystemInfoSync:()=>({windowWidth:1920,windowHeight:1080,pixelRatio:1}),
    createCanvas:()=>({getContext:()=>ctx}),
    createInnerAudioContext:()=>({play(){},stop(){}}),
    createImage(){
      return {width:100,height:100,set src(value){
        assert(fs.statSync(path.join(root,value)).size>50);
        if(!value.startsWith('town/'))assert(packages.includes(value.split('/')[0]));
        queueMicrotask(()=>this.onload());
      }};
    },
    showToast(o){error=o.title;},
    onHide(fn){hidden=fn;},
    loadSubpackage({name,success}){
      assert(fs.existsSync(path.join(root,name,'game.js')));
      packages.push(name);
      let progress;
      setImmediate(()=>{progress?.({progress:90,totalBytesWritten:100});success();});
      return {onProgressUpdate(fn){progress=fn;}};
    },
    async request(o) {
      assert(o.url.startsWith('http://127.0.0.1:19480/api/v1/'));
      calls.push(o.url.split('/').pop());
      try {
        const r=await fetch(o.url,{method:o.method,headers:o.header,body:JSON.stringify(o.data)});
        const data=await r.json();
        if(o.url.endsWith('/login')) uid=data.profile?.user_id;
        o.success({statusCode:r.status,data});
      }catch(e){o.fail(e);}
    },
    connectSocket({url}){
      assert(url.startsWith('ws://127.0.0.1:19500/'));
      const ws=socket=new WebSocket(url);
      return {onOpen(fn){ws.onopen=fn;},onClose(fn){ws.onclose=fn;},onError(fn){ws.onerror=fn;},
        onMessage(fn){ws.onmessage=e=>{const f=JSON.parse(e.data);if(f.players){frames++;latest=f;}fn(e);};},
        send(o){commands.push(JSON.parse(o.data).cmd);ws.send(o.data);},close(){ws.close();}};
    }
  };
  for(const t of ['Start','End','Cancel','Move'])sdk['onTouch'+t]=fn=>{handlers[t]=fn;};
  global[name]=sdk;
  const entry=path.join(root,'game.js');
  delete require.cache[entry];
  require(entry);
  await until(()=>error||handlers.Start,'menu');
  assert(!error);assert.deepEqual(packages,[]);assert.deepEqual(calls,[]);
  const tap=(x,y)=>{const e={changedTouches:[{identifier:1,clientX:x,clientY:y}]};handlers.Start(e);handlers.End(e);};
  return {tap,packages,messages,calls,commands,storage,hidden,show,
    get uid(){return uid;},get share(){return share;},get socket(){return socket;},get latest(){return latest;},get frames(){return frames;}};
}
async function play(label,name,id) {
  const peer=await boot(label,name);
  const {tap,packages,messages,calls,commands,hidden}=peer;
  tap(1640,745);
  await until(()=>messages.some(s=>String(s).includes('已登录')),'login');
  assert.deepEqual(calls,['login']);
  const x=id==='desert'?530:820;
  tap(x,895);tap(1060,855);assert.deepEqual(packages,[]);
  tap(x,895);tap(1390,855);
  await until(()=>peer.frames>=2,'server snapshots '+id);
  assert.deepEqual(packages,['battle',id]);
  assert.equal(peer.latest.map_id,id);
  tap(1755,855);
  await until(()=>commands.includes('place_bubble'),'place bubble');
  const first=peer.socket,room=peer.latest.room_id;
  first.close();
  await until(()=>peer.socket!==first && peer.socket.readyState===1,'reconnect websocket '+id);
  const before=peer.frames;
  await until(()=>peer.frames>before,'reconnect snapshots '+id);
  assert.equal(peer.latest.room_id,room);
  assert.equal(calls.filter(c=>c==='reconnect').length,1);
  assert.deepEqual(packages,['battle',id]);
  hidden();tap(1614,65);
  await until(()=>peer.socket.readyState===3,'leave');
  console.log('MINI_SANDBOX_OK',label,packages,peer.frames,calls,commands);
  delete global[name];
}
async function editor() {
  const author=await boot('WeChatPreview','wx');
  const yes=p=>p.tap(1390,855);
  const seen=(p,text)=>p.messages.includes(text);
  author.tap(1100,895);
  author.tap(1120,450);
  await until(()=>seen(author,'新建残局'),'my boards');
  assert.deepEqual(author.packages,[]);
  yes(author);
  await until(()=>seen(author,'下载并进入'),'editor package');
  yes(author);
  await until(()=>seen(author,'退出编辑'),'opened editor');
  const cell=(x,y)=>author.tap(960+(x-7)*61.4,562+(y-6)*61.4);
  cell(1,3);cell(3,1);
  author.tap(1530,875);
  cell(4,4);cell(6,6);
  author.tap(1530,1014);
  author.tap(1760,1014);
  author.tap(1755,855);
  yes(author);
  await until(()=>author.latest?.puzzle_id,'trial');
  const initial=author.latest;
  assert.equal(initial.crates.length,2);
  assert.equal(initial.bubbles_remaining,4);
  assert(initial.walls.some(c=>c.x===4&&c.y===4));
  assert(!initial.walls.some(c=>c.x===6&&c.y===6));
  author.tap(1755,855);
  await until(()=>seen(author,'已发布'),'author publication');
  assert.equal(author.latest.winner_team,1);
  yes(author);
  assert.match(author.share.query,/^room=[1-9][0-9]{5}$/);
  const guest=await boot('DouyinPreview','tt',{room:author.share.query.slice(5)});
  yes(guest);
  await until(()=>seen(guest,'开始破阵'),'friend invitation');
  yes(guest);
  await until(()=>seen(guest,'下载并进入'),'friend consent');
  yes(guest);
  await until(()=>guest.latest?.puzzle_id,'friend play');
  assert.notEqual(initial.room_id,guest.latest.room_id);
  assert.notEqual(author.uid,guest.uid);
  for(const k of ['puzzle_id','crates','walls','bubbles_remaining']) assert.deepEqual(initial[k],guest.latest[k]);
  guest.tap(1755,855);
  await until(()=>seen(guest,'破阵成功'),'friend clear');
  for(const p of [author,guest]) {
    assert.equal(p.latest.winner_team,1);
    assert.equal(p.latest.bubbles_remaining,3);
    assert.deepEqual(p.packages,['battle']);
  }
  console.log('MINI_EDITOR_OK wx created and verified, tt joined by share, both cleared');
  delete global.wx;delete global.tt;
}

async function challenges() {
  const yes=p=>p.tap(1390,855), alt=p=>p.tap(1060,855);
  const has=(p,s)=>p.messages.includes(s);
  const host=await boot('WeChatPreview','wx');
  host.tap(1100,895);
  alt(host);
  host.tap(1150,610); // rusher
  yes(host);
  host.tap(1150,450); // 90 seconds
  host.tap(1150,690); // banter off
  yes(host);
  await until(()=>has(host,'分享挑战'),'published tactic');
  assert.deepEqual(host.packages,[]);
  host.tap(550,745);
  assert.match(host.share.title,/挑战码 [1-9][0-9]{5}$/);
  const code=host.share.query.slice(5);
  const guest=await boot('DouyinPreview','tt',{room:code});
  yes(guest);
  await until(()=>has(guest,'单人挑战'),'shared tactic');
  assert.deepEqual(guest.packages,[]);
  yes(host);yes(guest);
  await until(()=>has(host,'下载并进入')&&has(guest,'下载并进入'),'both consent');
  yes(host);yes(guest);
  const both=f=>[host,guest].every(p=>p.latest&&f(p.latest));
  await until(()=>both(s=>s.challenge_code===code),'same code');
  assert.notEqual(host.latest.room_id,guest.latest.room_id);
  assert.deepEqual(host.latest.crates,guest.latest.crates);
  assert(both(s=>s.players[1].persona==='rusher' && s.remaining_sec>80 && s.remaining_sec<=90));
  host.tap(1755,855);guest.tap(1755,855);
  await until(()=>both(s=>s.phase==='finished'),'template end');
  for(const p of [host,guest]) {
    assert(has(p,'再战与分享'));
    assert.deepEqual(p.packages,['battle']);
  }
  alt(guest);alt(host);
  host.messages.length=0;guest.messages.length=0;
  host.tap(1100,895);yes(host);
  await until(()=>has(host,'下一项'),'saved template');
  // Community boards may sort before the official puzzle; choose the intended level by title.
  for(let i=0;i<100 && !has(host,'一泡双箱入门残局');i++) alt(host);
  assert(has(host,'一泡双箱入门残局'));
  yes(host);
  assert(has(host,'开始破阵'));
  host.tap(550,745);
  const puzzle=host.share.query.slice(5);
  assert.notEqual(puzzle,code);
  guest.show({query:{room:puzzle}});
  yes(guest);
  await until(()=>has(guest,'开始破阵'),'puzzle invite');
  yes(guest);yes(host);
  await until(()=>both(s=>s.mode==='workshop_puzzle'),'puzzle run');
  assert(both(s=>s.puzzle_id==='puz_official_1'));
  assert.deepEqual(host.latest.walls,guest.latest.walls);
  assert.deepEqual(host.latest.crates,guest.latest.crates);
  assert(both(s=>s.bubbles_remaining===4));
  host.tap(1755,855);guest.tap(1755,855);
  await until(()=>both(s=>s.phase==='finished'),'puzzle end');
  for(const p of [host,guest]){
    assert(has(p,'破阵未成'));
    assert.deepEqual(p.packages,['battle']);
  }
  console.log('MINI_CHALLENGES_OK wx -> tt tactic, verified puzzle, same layouts, no repeated package');
  delete global.wx;delete global.tt;
}

async function pair() {
  const host=await boot('WeChatPreview','wx');
  const yes=p=>p.tap(1390,855),alt=p=>p.tap(1060,855);
  const has=(p,text)=>p.messages.includes(text);
  host.tap(1650,650);yes(host);alt(host);yes(host); // desert friend room
  assert.deepEqual(host.packages,[]);
  yes(host);
  await until(()=>has(host,'等好友准备'),'wait for friends');
  alt(host);
  assert.match(host.share.query,/^room=[1-9][0-9]{5}$/);
  const room=host.share.query.slice(5);
  const guest=await boot('DouyinPreview','tt',{room});
  assert(has(guest,'好友邀请'));
  alt(guest);
  guest.show({query:{room:'invalid'}});
  assert.deepEqual(guest.calls,[]);
  guest.show({query:{room}});
  yes(guest);
  await until(()=>has(guest,'下载并进入'),'guest consent');
  assert.deepEqual(guest.packages,[]);
  assert(!guest.calls.includes('join'));
  yes(guest);
  await until(()=>has(guest,'准备'),'guest joined');
  assert.deepEqual(guest.packages,['battle','desert']);
  yes(guest);
  await until(()=>has(host,'开战'),'host ready');
  yes(host);
  await until(()=>host.frames>1&&guest.frames>1,'both in battle');
  assert.equal(guest.latest.room_id,host.latest.room_id);
  assert.equal(guest.latest.players.filter(p=>!p.is_bot).length,2);
  assert(guest.calls.includes('reconnect'));
  for(const p of [host,guest]) {
    assert.deepEqual(p.packages,['battle','desert']);
    assert(!p.calls.includes('complete')||p.storage.size>0);
    assert(p.calls.includes('start')===(p===host));
  }
  const tutorial=has(host,'跳过引导');
  if(tutorial) {
    host.tap(1614,163);
    await until(()=>host.calls.includes('complete')&&[...host.storage.keys()].some(k=>k.startsWith('lh-guide-')),'skip saves');
  }
  host.tap(1755,855);
  await until(()=>guest.latest.bubbles?.length,'guest sees host bubble');
  await until(()=>host.latest.phase==='finished' && guest.latest.phase==='finished','paired settlement');
  assert(has(host,'再接再厉') && has(guest,'胜利'));
  console.log('MINI_FRIENDS_OK wx + tt, cold/warm invite, consent, ready, private tickets, bubble, both results');
  const first=host.latest.room_id;
  for (const p of [host, guest]) {
    assert(has(p,'原班再战'));
    p.messages.length=0;yes(p);
  }
  await until(()=>has(host,'开战') && has(guest,'取消准备'),'desert rematch ready');
  yes(host);
  await until(()=>host.latest.room_id!==first && guest.latest.room_id===host.latest.room_id &&
    guest.latest.players.every(m=>m.connected),'desert rejoin');
  guest.tap(1755,855);
  await until(()=>host.latest.phase==='finished' && guest.latest.phase==='finished','second paired settlement');
  for (const p of [host,guest]) {
    assert.equal(p.latest.winner_team,1);
    assert(p.messages.some(s=>String(s).includes('青队 1 比 1 朱队')));
    assert.deepEqual(p.packages,['battle','desert']);
    assert.equal(p.calls.filter(route=>route==='join'||route==='create').length,1);
  }
  console.log('MINI_PAIR_REMATCH_OK wx + tt, desert loaded once, tied 1-1');
  delete global.wx;delete global.tt;
}
async function squad() {
  const yes=p=>p.tap(1390,855), extra=p=>p.tap(545,749);
  const host=await boot('WeChatPreview','wx');
  const peers=[host], has=(p,s)=>p.messages.includes(s);
  host.tap(1650,650);extra(host);yes(host);yes(host);
  await until(()=>has(host,'等满四人'),'strict lobby');
  host.tap(1060,855);
  const room=host.share.query.slice(5);
  for(const name of ['tt','wx','tt']) {
    const p=await boot(name==='tt'?'DouyinPreview':'WeChatPreview',name,{room});
    peers.push(p);yes(p);
    await until(()=>has(p,'下载并进入'),'download consent');
    assert.deepEqual(p.packages,[]);
    yes(p);
    await until(()=>p.calls.includes('join')&&p.messages.some(s=>String(s).includes('/4')),'joined');
  }
  assert.equal(new Set(peers.map(p=>p.uid)).size,4);
  await until(()=>has(host,'换搭档'),'host can change partner');
  for(const p of peers) p.messages.length=0;
  extra(host);
  await until(()=>peers.every(p=>p.messages.some(s=>String(s).startsWith('4  青队'))),'updated team list');
  for(const guest of peers.slice(1)) yes(guest);
  await until(()=>has(host,'开战'),'four ready');
  yes(host);
  const all=check=>peers.every(p=>p.latest&&check(p.latest));
  const me=(s,p)=>s.players.find(m=>m.user_id===p.uid);
  await until(()=>all(s=>s.players.length===4&&s.players.every(m=>m.connected&&!m.is_bot)),'four sockets');
  const ally=peers[3], skill=()=>ally.tap(1630,305);
  for(const p of peers) {
    assert.deepEqual(p.packages,['battle']);
    assert.deepEqual(peers.map(x=>me(p.latest,x).team_id),[1,2,2,1]);
  }
  host.tap(1755,855);
  await until(()=>all(s=>me(s,host).state==='trapped'),'host trapped');
  skill();
  await until(()=>all(s=>me(s,ally).rescues===1&&me(s,ally).needles===0),'remote rescue');
  host.tap(1630,305);
  await until(()=>all(s=>me(s,host).combo_ticks>0),'combo invite');
  skill();
  await until(()=>all(s=>me(s,host).shield_ticks>0&&me(s,ally).shield_ticks>0),'shared shield');
  for (const p of peers.slice(1,3)) p.tap(1755,855);
  await until(()=>all(s=>s.phase==='finished'&&s.winner_team===1),'four settlements');
  assert.equal(new Set(peers.map(p=>p.latest.tick)).size,1);
  assert(peers.every(p=>has(p,me(p.latest,p).team_id===1?'胜利':'再接再厉')));
  console.log('MINI_SQUAD_OK 2 wx + 2 tt, partner swap, rescue, combo, team 1 won at tick',host.latest.tick);
  const prior = host.latest.room_id;
  for(const p of peers) {
    assert(has(p,'原班再战'));
    p.messages.length=0;
    yes(p);
  }
  await until(()=>has(host,'开战') && peers.every(p=>p.messages.some(t=>String(t).includes('第 2 局'))),'rematch ready');
  yes(host);
  await until(()=>all(s=>s.room_id!==prior && s.players.length===4 &&
    s.players.every(m=>m.connected&&!m.is_bot)), 'rejoined with fresh tickets');
  assert.equal(new Set(peers.map(p=>p.latest.room_id)).size,1);
  for(const p of peers) {
    assert.deepEqual(peers.map(x=>me(p.latest,x).team_id),[1,2,2,1]);
    assert(p.latest.players.every(m=>m.needles===1 && !m.rescues && !m.combo_used && !m.shield_ticks));
  }
  host.tap(1755,855);
  ally.tap(1755,855);
  await until(()=>all(s=>s.phase==='finished'&&s.winner_team===2),'second settlement');
  assert.equal(new Set(peers.map(p=>p.latest.tick)).size,1);
  for(const p of peers) {
    assert.deepEqual(p.packages,['battle']);
    assert(p.messages.some(t=>String(t).includes('青队 1 比 1 朱队')));
    assert(!p.commands.includes('resign'));
  }
  console.log('MINI_REMATCH_OK 2 wx + 2 tt, no redownload, tied 1-1 at tick',host.latest.tick);
  delete global.wx;delete global.tt;
}
(async()=>{
  for(const platform of ['minigame_wechat','minigame_douyin'])await auth(platform);
  if(process.argv.includes('--live')) {
    await play('WeChatPreview','wx','desert');
    await play('DouyinPreview','tt','pig');
    await pair();
    await squad();
    await challenges();
    await editor();
  }
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>process.exit(process.exitCode||0));
