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
  console.log('MOCK_CHANNEL_OK',platform);
}

async function boot(label, name, launch) {
  const root=path.resolve(__dirname, '../client/Builds',label);
  const handlers={},packages=[],calls=[],messages=[],commands=[];
  let error, socket, latest, frames=0, hidden;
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
        o.success({statusCode:r.status,data:await r.json()});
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
    get share(){return share;},get socket(){return socket;},get latest(){return latest;},get frames(){return frames;}};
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
async function pair() {
  const host=await boot('WeChatPreview','wx');
  const yes=p=>p.tap(1390,855),alt=p=>p.tap(1060,855);
  const has=(p,text)=>p.messages.includes(text);
  host.tap(1650,650);yes(host);yes(host);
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
  assert.deepEqual(guest.packages,['battle']);
  yes(guest);
  await until(()=>has(host,'开战'),'host ready');
  yes(host);
  await until(()=>host.frames>1&&guest.frames>1,'both in battle');
  assert.equal(guest.latest.room_id,host.latest.room_id);
  assert.equal(guest.latest.players.filter(p=>!p.is_bot).length,2);
  assert(guest.calls.includes('reconnect'));
  for(const p of [host,guest]) {
    assert.deepEqual(p.packages,['battle']);
    assert(!p.calls.includes('complete')||p.storage.size>0);
    assert(p.calls.includes('start')===(p===host));
  }
  const tutorial=has(host,'跳过引导');
  if(tutorial) {
    host.tap(1614,163);
    await until(()=>host.calls.includes('complete')&&host.storage.size,'skip saves');
  }
  host.tap(1755,855);
  await until(()=>guest.latest.bubbles?.length,'guest sees host bubble');
  await until(()=>host.latest.phase==='finished' && guest.latest.phase==='finished','paired settlement');
  assert(has(host,'再接再厉') && has(guest,'胜利'));
  console.log('MINI_FRIENDS_OK wx + tt, cold/warm invite, consent, ready, private tickets, bubble, both results');
  delete global.wx;delete global.tt;
}
(async()=>{
  for(const platform of ['minigame_wechat','minigame_douyin'])await auth(platform);
  if(process.argv.includes('--live')) {
    await play('WeChatPreview','wx','desert');
    await play('DouyinPreview','tt','pig');
    await pair();
  }
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>process.exit(process.exitCode||0));
