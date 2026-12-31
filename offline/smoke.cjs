const assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
(async()=>{
  let browser;
  for(let n=0;n<120;n++){try{browser=await chromium.connectOverCDP('http://127.0.0.1:9222');if(browser)break}catch{}await new Promise(r=>setTimeout(r,1000))}
  assert.ok(browser,'installed app CDP connection');
  let page;
  const errors=[];
  try{
    const context=browser.contexts()[0];
    page=context.pages().find(p=>p.url().startsWith('http://127.0.0.1:'))||context.pages()[0]||await context.waitForEvent('page',{timeout:120000});
    page.on('pageerror',e=>{errors.push(e.message);console.error('PAGE ERROR:',e.stack||e.message)});
    page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log('RENDERER:',m.type(),m.text().slice(0,600))});
    await page.waitForURL(/http:\/\/127\.0\.0\.1:\d+\/\?offline=1/,{timeout:120000});
    const origin=new URL(page.url()).origin;
    await context.route('**/*',route=>{const url=route.request().url();return url.startsWith(origin+'/')||url.startsWith('data:')||url.startsWith('blob:'+origin)?route.continue():route.abort()});
    await page.locator('#game').waitFor({state:'visible',timeout:120000});
    await page.waitForFunction(()=>window.ccReady===true||document.getElementById('bootretry')?.style.display==='block'||window.ccFrameFailed===true,{},{timeout:180000});
    const boot=await page.evaluate(()=>({ready:window.ccReady===true,frameFailed:window.ccFrameFailed===true,title:document.title,detail:document.getElementById('bootdetail')?.textContent,error:document.getElementById('error')?.textContent,backend:window.ccGraphicsBackend,software:window.ccSoftwareGraphics,quality:typeof quality==='undefined'?null:quality}));
    console.log('BOOT:',JSON.stringify(boot));
    assert.ok(boot.ready&&!boot.frameFailed,'Game boot failed: '+JSON.stringify(boot));
    await page.locator('#bootmsg').waitFor({state:'hidden',timeout:10000});
    assert.equal(await page.locator('#onlineMenu').isDisabled(),true);
    await page.locator('#free').click({timeout:180000});
    await page.waitForFunction(()=>typeof scene!=='undefined'&&scene==='play'&&typeof player!=='undefined'&&player&&Number.isFinite(player.x),{},{timeout:120000});
    await page.locator('#hud').waitFor({state:'visible',timeout:120000});
    const before=await page.evaluate(()=>({x:player.x,z:player.z,render:!!document.querySelector('#game').getContext('webgl2')||!!document.querySelector('#game').getContext('webgl')}));
    assert.ok(before.render,'real WebGL context');
    await page.screenshot({path:'game-before.png',timeout:120000});
    for(const key of ['w','d','s']){await page.keyboard.down(key);try{await page.waitForFunction(p=>Math.hypot(player.x-p.x,player.z-p.z)>.1,before,{timeout:15000});break}catch(e){if(e.name!=='TimeoutError')throw e}finally{await page.keyboard.up(key)}}
    const after=await page.evaluate(()=>({x:player.x,z:player.z}));
    assert.ok(Math.hypot(after.x-before.x,after.z-before.z)>.1,'player moves in free play');
    await page.screenshot({path:'game-after.png',timeout:120000});
    assert.equal(await page.evaluate(()=>window.ccFrameFailed===true),false,'no render loop failure');
    assert.deepEqual(errors,[],'no unhandled page errors');
    console.log('PASS: installed Windows game, loopback-only, original WebGL, free play and motion');
  }catch(err){
    if(page){
      try{console.error('START DIAGNOSTICS:',JSON.stringify(await page.evaluate(()=>({title:document.title,detail:document.getElementById('bootdetail')?.textContent,error:document.getElementById('error')?.textContent,ready:window.ccReady,frameFailed:window.ccFrameFailed,scene:typeof scene==='undefined'?null:scene,backend:window.ccGraphicsBackend}))));await page.screenshot({path:'game-boot-failure.png',timeout:10000})}catch(e){console.error('Diagnostic screenshot:',e.message)}
    }
    throw err;
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
