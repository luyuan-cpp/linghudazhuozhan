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
  const sdk={login(args) {
    logins++;
    if(platform==='minigame_douyin') assert.equal(args.force, true);
    args.success({code:'one-time',isLogin:true});
  },request(args) {
    requests++;
    assert.deepEqual(args.data,{platform,channel_app_id:cfg.appid,nickname:'灵葫道友',channel_ticket:'one-time'});
    assert.equal(args.url,cfg.origin+'/api/v1/auth/login');
    args.success({statusCode:200,data:{ok:true,token:'test-session',verified_channel:true,
      expires_at:Math.floor(Date.now()/1000)+300,profile:{platform,user_id:'ch_unit'}}});
  }};
  const service=channel(sdk,cfg);
  await Promise.all([service.login(),service.login()]);
  assert.equal(logins,1);assert.equal(requests,1);assert(service.loggedIn);
  for(const override of [
    {getAccountInfoSync:()=>({miniProgram:{appId:'wrong'}})},
    {login:p=>p.success({anonymousCode:'anonymous',isLogin:false})},
    {login:p=>p.fail({})},
    {request:p=>p.success({statusCode:200,data:{ok:true,token:'guest',verified_channel:false}})},
    {request:p=>p.success({statusCode:401,data:{ok:false}})}
  ]) {
    const other=channel({...sdk,...override},cfg);
    await assert.rejects(()=>other.login());assert(!other.loggedIn);
  }
  console.log('MOCK_CHANNEL_OK',platform);
}

async function play(label, name, id) {
  const root=path.resolve(__dirname, '../client/Builds',label);
  const handlers={},packages=[],calls=[],messages=[],commands=[];
  let error, socket, latest, frames=0, hidden;
  const ctx=new Proxy({fillText(text){messages.push(text);}}, {get:(o,k)=>o[k]||(()=>{})});
  const sdk={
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
  require(path.join(root,'game.js'));
  await until(()=>error||handlers.Start,'menu');
  assert(!error);assert.deepEqual(packages,[]);assert.deepEqual(calls,[]);
  const tap=(x,y)=>{const e={changedTouches:[{identifier:1,clientX:x,clientY:y}]};handlers.Start(e);handlers.End(e);};
  tap(1640,745);
  await until(()=>messages.some(s=>String(s).includes('已登录')),'login');
  assert.deepEqual(calls,['login']);
  const x=id==='desert'?530:820;
  tap(x,895);tap(1060,855);assert.deepEqual(packages,[]);
  tap(x,895);tap(1390,855);
  await until(()=>frames>=2,'server snapshots '+id);
  assert.deepEqual(packages,['battle',id]);
  assert.equal(latest.map_id,id);
  tap(1755,855);
  await until(()=>commands.includes('place_bubble'),'place bubble');
  hidden();tap(1614,65);
  await until(()=>socket.readyState===3,'leave');
  console.log('MINI_SANDBOX_OK',label,packages,frames,calls,commands);
  delete global[name];
}
(async()=>{
  for(const platform of ['minigame_wechat','minigame_douyin'])await auth(platform);
  if(process.argv.includes('--live')) {
    await play('WeChatPreview','wx','desert');
    await play('DouyinPreview','tt','pig');
  }
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>process.exit(process.exitCode||0));
