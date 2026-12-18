// Local HTML and MP4 smoke test. Uses an empty disposable Edge directory and a loopback-only port.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const D=path.resolve(__dirname,'..'),W=path.join(D,'work'),wait=ms=>new Promise(r=>setTimeout(r,ms));
fs.mkdirSync(W,{recursive:true});
const profile=fs.mkdtempSync(path.join(W,'qa_edge_'));
const browser=spawn('C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',[
    '--headless=new','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0',
    '--no-first-run','--no-default-browser-check','--disable-extensions','--disable-sync','--disable-background-networking',
    '--disable-features=msEdgeFirstRunExperience','--autoplay-policy=no-user-gesture-required','--mute-audio','about:blank'
],{windowsHide:true,stdio:['ignore','ignore','ignore']});
const out={};let ws,idx=0,session;const pending=new Map();
function send(method,params={},sessionId){
  return new Promise((resolve,reject)=>{
    const id=++idx;const timeout=setTimeout(()=>{pending.delete(id);reject(Error(method+' timed out'))},12000);
    pending.set(id,m=>{clearTimeout(timeout);if(m.error)reject(Error(JSON.stringify(m.error)));else resolve(m.result)});
    ws.send(JSON.stringify({method,params,sessionId,id}));
  })
}
async function js(expression){
 const v=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},session);
 if(v.exceptionDetails)throw Error(JSON.stringify(v.exceptionDetails));return v.result.value;
}
async function until(expr){for(let k=0;k<100;k++){if(await js(expr))return;await wait(100)}throw Error('timeout '+expr)}
async function test(){
 const portfile=path.join(profile,'DevToolsActivePort');for(let i=0;i<150&&!fs.existsSync(portfile);i++)await wait(100);
 const [port,endpoint]=fs.readFileSync(portfile,'utf8').trim().split(/\r?\n/);assert(/^\d+$/.test(port)&&endpoint.startsWith('/devtools/browser/'));
 ws=new WebSocket('ws://127.0.0.1:'+port+endpoint);
 await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
 ws.onmessage=({data})=>{const m=JSON.parse(data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};
 out.browser=(await send('Browser.getVersion')).product;
 let {targetId}=await send('Target.createTarget',{url:'about:blank'});
 session=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 const resize=(width,height)=>send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},session);
 await resize(1500,1000);
 await send('Page.navigate',{url:pathToFileURL(path.join(D,'review.html')).href},session);
 await until("document.readyState==='complete' && !!document.querySelector('#film') && (v.readyState>0||v.error)");
 out.media=await js("({title:document.title,width:v.videoWidth,height:v.videoHeight,duration:v.duration,error:v.error&&v.error.message,shots:rows.length,keys:document.querySelectorAll('.keys a').length,images:[...document.images].filter(im=>im.naturalWidth>0).length,desktopOverflow:document.body.scrollWidth-innerWidth})");
 console.log(out);assert.equal(out.media.error,null);assert.equal(out.media.duration,60.5);assert.equal(out.media.width,1920);assert.equal(out.media.height,1080);assert.equal(out.media.images,22);assert.equal(out.media.shots,16);assert.equal(out.media.keys,6);
 const picture=async name=>fs.writeFileSync(path.join(W,name+'.jpg'),Buffer.from((await send('Page.captureScreenshot',{format:'jpeg',quality:90},session)).data,'base64'));
 await picture('qa_desktop');
 await js("v.muted=true;rows[4].click()");await until("!v.paused && !v.seeking && v.currentTime>13.12 && v.readyState>=2");
 out.glass=await js("v.pause();({time:v.currentTime,frame:frame(),display:$('#tc').textContent,active,decoded:v.getVideoPlaybackQuality().totalVideoFrames})");
 assert.equal(out.glass.active,4);
 await js("$('#speed').value='0.5'.replace('0.','.');$('#speed').dispatchEvent(new Event('change'));rows[13].click()");
 await until("v.currentTime>42.1 && !v.paused && !v.seeking");
 out.palace=await js("v.pause();({time:v.currentTime,rate:v.playbackRate,active,frame:frame()})");
 assert.equal(out.palace.active,13);assert.equal(out.palace.rate,.5);
 await js("$('#next').click()");await until("!v.seeking && active===14 && frame()===1470");
 await js("$('#forward').click()");await until("!v.seeking && frame()===1471");
 await js("$('#back').click()");await until("!v.seeking && frame()===1470");
 out.frame_step=[1470,1471,1470];
 await js("v.playbackRate=1;rows[15].click()");await until("v.ended && v.currentTime>=60.49");out.end=await js("({time:v.currentTime,frame:frame(),active,ready:v.readyState,error:v.error?.message||null})");assert.equal(out.end.active,15);assert.equal(out.end.error,null);
 await resize(390,844);await wait(250);out.mobileOverflow=await js("document.body.scrollWidth-innerWidth");assert(out.mobileOverflow<=0 && out.media.desktopOverflow<=0);
 await js("seek(1580,false)");await until("!v.seeking && frame()===1580");await wait(100);await picture('qa_mobile');
 out.passed=true;console.log(out);fs.writeFileSync(path.join(D,'logs','browser_check.json'),JSON.stringify(out,null,2));
}
test().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
 if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()}else if(browser.exitCode===null){browser.kill()}
});
